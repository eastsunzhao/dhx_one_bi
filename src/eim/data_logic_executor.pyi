# -*- coding: utf-8 -*-
import asyncio
import csv
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any

import aiofiles
from requests_toolbelt.multipart.encoder import MultipartEncoder

from src.eim.constants.eim_constants import *
from src.util.http_util import HttpClientWrapper, HttpUtil
from src.util.logger_config import app_logger
from src.util.unify_process_util import UnifyProcessUtil


def operation_table_url(base_url, table_name):
    """Generate base URL for table operations"""
    return f"{base_url}api/data/v9.1/{table_name}s"

def add_modifiedon_rule(url, modifiedon_value, pr_type, is_digital_modified):
    """Add modifiedon filter rule to URL"""
    if modifiedon_value > 0:
        url += build_last_x_days_filter(ADMIN_DATA_MODIFIED_ON, modifiedon_value)

    return url


def build_last_x_days_filter(property_name: str, days: int) -> str:
    """
    构造LastXDays过滤条件

    Args:
        property_name: 属性名称
        days: 天数

    Returns:
        str: LastXDays过滤条件字符串
    """
    return f"$filter=(Microsoft.Dynamics.CRM.LastXDays(PropertyName='{property_name}',PropertyValue={days}))"


def generator_parameter_url(base_url, eq_parameters=None, ne_parameters=None, select_list=None):
    """Add query parameters to URL"""
    # This would implement the logic from GeneratorParameterUrl extension method
    # Implementation details depend on the specific logic in that method
    params = []

    # Add equality parameters
    if eq_parameters:
        for key, value in eq_parameters.items():
            params.append(f"{key} eq '{value}'")

    # Add non-equality parameters
    if ne_parameters:
        for key, value in ne_parameters.items():
            params.append(f"{key} ne '{value}'")

    # Add select parameters
    if select_list:
        select_str = ",".join(select_list)
        params.append(f"$select={select_str}")

    if params:
        separator = "&" if "?" in base_url else "?"
        base_url += separator + "&".join(params)

    return base_url


def convert_value_type(value: Any, target_type: str) -> Any:
    """
    转换值的类型
    :param value: 原始值
    :param target_type: 目标类型
    :return: 转换后的值
    """
    if value is None:
        return value

    try:
        if target_type == "string":
            return str(value)
        elif target_type == "integer":
            return int(value)
        elif target_type == "decimal":
            return float(value)
        elif target_type == "boolean":
            return bool(value)
        else:
            return str(value)  # 默认转为字符串
    except (ValueError, TypeError) as e:
        app_logger.warning(f"Failed to convert value {value} to type {target_type}: {str(e)}")
        return str(value)  # 转换失败时返回字符串


def apply_processing_logic(value: Any, processing_logic: str) -> Any:
    """
    应用处理逻辑
    :param value: 原始值
    :param processing_logic: 处理逻辑
    :return: 处理后的值
    """
    if not processing_logic or not value:
        return value

    # 根据处理逻辑应用相应的处理方法
    if processing_logic == ANONYMIZE_SHA256_WITH_SALT:
        # 使用SHA256加盐处理
        digest, salt = UnifyProcessUtil.sha256_with_salt(str(value))
        return digest
    elif processing_logic == ANONYMIZE_AGG_WEEK_MONDAY:
        # 使用日期弹性化处理
        return UnifyProcessUtil.date_malleablising_week(value)
    elif processing_logic == ANONYMIZE_AGG_WEIGHT:
        # 体重范围聚合
        return UnifyProcessUtil.aggregate_weight_to_range_v1(value)
    elif processing_logic == ANONYMIZE_AGG_AGE:
        # 年龄范围聚合
        return UnifyProcessUtil.aggregate_age_to_range_v1(value)
    else:
        # 未知处理逻辑，返回原值
        app_logger.warning(f"Unknown processing logic: {processing_logic}")
        return value

def get_prm_headers(access_token):
    """
    获取PRM请求头
    """
    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

class DataLogicExecutor:
    def __init__(self):
        # These would be initialized in constructor in real implementation
        self._prm_url = ""
        self._prm_access_token = ""
        self._cos_url = ""
        self._modifiedon_data_number = 1
        self._inbound_number = 0
        self._type = ""
        self._dim_html = ""
        self._message = ""
        self._file_name = f"PRM-{datetime.utcnow().strftime('%Y-%m-%d %H-%M-%S')}"
        self._COSINFOWRITEID = os.environ.get('COSINFOID', 'DEFAULT_COSINFOID')
        self._date_format = '%Y-%m-%d'
        self._mapping_conf_list = []  # mapping conf json list
        self._logger = None
        self._http_client: Optional[HttpClientWrapper] = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        # 初始化共享HTTP客户端
        self._http_client = HttpClientWrapper(timeout=30, max_retries=3)
        await self._http_client.create_session()
        app_logger.info("HTTP client connection pool initialized")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self._http_client:
            await self._http_client.close_session()
            app_logger.info("HTTP client connection pool closed")

    async def execute(self):
        """
        执行主逻辑（支持并发处理）
        :return: 执行结果状态
        """
        app_logger.info(f"Starting execution.type: {self._type}")
        # 确保输出目录存在
        output_dir = os.path.join(os.getcwd(), "file")
        os.makedirs(output_dir, exist_ok=True)

        # 使用异步上下文管理器确保HTTP客户端正确初始化和清理
        async with self:
            try:
                # 并发处理所有映射配置
                tasks = [self.process_mapping_config(mapping_conf)
                         for mapping_conf in self._mapping_conf_list]

                results = await asyncio.gather(*tasks, return_exceptions=True)

                # 统计成功和失败的数量
                success_count = sum(1 for result in results if not isinstance(result, Exception))
                failure_count = len(results) - success_count

                app_logger.info(f"Execution completed. Success: {success_count}, Failed: {failure_count}")
                return {"success": success_count, "failed": failure_count}

            except Exception as e:
                app_logger.error(f"Execution failed with critical error: {str(e)}")
                raise
            finally:
                app_logger.info(f"End execution.type: {self._type}")

    async def process_mapping_config(self, mapping_conf: Dict):
        """
        处理单个映射配置
        :param mapping_conf: 映射配置
        :return:
        """
        table_alias = mapping_conf.get(MAPPING_CONF_TABLE_ALIAS, "")
        join_field = mapping_conf.get(MAPPING_CONF_JOIN_FIELD, "")
        platform_source_table = mapping_conf.get(MAPPING_CONF_PLATFORM_SOURCE_TABLE, "")
        prm_source_table = mapping_conf.get(MAPPING_CONF_PRM_SOURCE_TABLE, "")
        platform_fields_mapping = mapping_conf.get(MAPPING_CONF_PLATFORM_FIELDS_MAPPING, [])
        prm_fields_mapping = mapping_conf.get(MAPPING_CONF_PRM_FIELDS_MAPPING, [])

        app_logger.info(f"Processing mapping config for table: {table_alias}")

        # 获取平台表数据
        platform_data = await self.fetch_platform_data(platform_source_table, platform_fields_mapping)

        # 获取PRM表数据
        prm_data = await self.fetch_prm_data(prm_source_table, prm_fields_mapping)

        # 合并数据
        merged_data = self.merge_data(table_alias, platform_data, prm_data, join_field,
                                      platform_fields_mapping, prm_fields_mapping)

        # 保存到CSV文件并上传
        if merged_data and len(merged_data) > 0:
            self._inbound_number += len(merged_data) if merged_data else 0
            count = len(merged_data) if merged_data else 0
            file_path, file_name = await self.save_to_csv(merged_data, table_alias)
            # 使用push_data方法上传数据
            await self.push_data_to_cos(file_path, file_name, table_alias)
        else:
            app_logger.warning(f"No data to process for table {table_alias}")

    async def fetch_platform_data(self, table_name: str, fields_mapping: List[Dict]) -> List[Dict]:
        """
        获取平台表数据
        :param table_name: 表名
        :param fields_mapping: 字段映射配置
        :return: 数据列表
        """
        if not table_name:
            return []

        # 提取需要查询的字段
        select_list = [field[MAPPING_CONF_SOURCE_FIELD_NAME] for field in fields_mapping
                       if field.get(MAPPING_CONF_SOURCE_FIELD_NAME)]

        try:
            data = await self.get_table_info(
                entity_name=table_name,
                select_list=select_list if select_list else None
            )
            app_logger.info(f"Fetched {len(data) if data else 0} records from platform table {table_name}")
            return data if data else []
        except Exception as e:
            app_logger.error(f"Failed to fetch platform data from {table_name}: {str(e)}")
            return []

    async def fetch_prm_data(self, table_name: str, fields_mapping: List[Dict]) -> List[Dict]:
        """
        获取PRM表数据
        :param table_name: 表名
        :param fields_mapping: 字段映射配置
        :return: 数据列表
        """
        if not table_name:
            return []

        # 提取需要查询的字段
        select_list = [field[MAPPING_CONF_SOURCE_FIELD_NAME] for field in fields_mapping
                       if field.get(MAPPING_CONF_SOURCE_FIELD_NAME)]

        try:
            data = await self.get_table_info(
                entity_name=table_name,
                select_list=select_list if select_list else None
            )
            app_logger.info(f"Fetched {len(data) if data else 0} records from PRM table {table_name}")
            return data if data else []
        except Exception as e:
            app_logger.error(f"Failed to fetch PRM data from {table_name}: {str(e)}")
            return []

    def merge_data(self, table_alias: str, platform_data: List[Dict], prm_data: List[Dict],
                   join_field: str, platform_fields_mapping: List[Dict],
                   prm_fields_mapping: List[Dict]) -> List[Dict]:
        """
        合并平台数据和PRM数据
        :param table_alias:
        :param platform_data: 平台数据
        :param prm_data: PRM数据
        :param join_field: 关联字段
        :param platform_fields_mapping: 平台字段映射
        :param prm_fields_mapping: PRM字段映射
        :return: 合并后的数据
        """
        if not platform_data and not prm_data:
            return []

        # 创建PRM数据的索引，便于快速查找
        prm_index = {}
        if prm_data and join_field:
            for record in prm_data:
                join_value = record.get(join_field)
                if join_value:
                    prm_index[join_value] = record

        merged_data = []

        # 处理平台数据
        for platform_record in platform_data:
            # 处理平台字段映射
            processed_platform_record = self.process_field_mappings(
                table_alias, platform_record, platform_fields_mapping)

            # 如果有PRM数据，尝试合并
            if join_field and prm_data:
                join_value = platform_record.get(join_field)
                if join_value and join_value in prm_index:
                    prm_record = prm_index[join_value]
                    # 处理PRM字段映射
                    processed_prm_record = self.process_field_mappings(
                        table_alias, prm_record, prm_fields_mapping)
                    # 合并两条记录
                    merged_record = {**processed_platform_record, **processed_prm_record}
                    merged_data.append(merged_record)
                else:
                    # 没有关联的PRM数据，只保留平台数据
                    merged_data.append(processed_platform_record)
            else:
                # 没有PRM数据或不需要关联，只保留平台数据
                merged_data.append(processed_platform_record)

        # 处理只有PRM数据没有平台数据的情况
        if prm_data and join_field and not platform_data:
            for prm_record in prm_data:
                processed_prm_record = self.process_field_mappings(
                    table_alias, prm_record, prm_fields_mapping)
                merged_data.append(processed_prm_record)

        app_logger.info(f"Merged data count: {len(merged_data)}")
        return merged_data

    def process_field_mappings(self, table_alias: str, record: Dict, fields_mapping: List[Dict]) -> Dict:
        """
        处理字段映射
        :param table_alias:
        :param record: 原始记录
        :param fields_mapping: 字段映射配置
        :return: 处理后的记录
        """
        processed_record = {}

        for field_mapping in fields_mapping:
            source_field_name = field_mapping.get(MAPPING_CONF_SOURCE_FIELD_NAME)
            if not source_field_name or source_field_name not in record:
                continue

            # 获取源字段值
            source_value = record.get(source_field_name)

            # 确定目标字段名
            target_field_name = field_mapping.get(MAPPING_CONF_TARGET_FIELD_NAME)
            if not target_field_name:
                target_field_name = source_field_name

            # 确定目标字段类型
            target_field_type = field_mapping.get(MAPPING_CONF_TARGET_FIELD_TYPE)
            if not target_field_type:
                target_field_type = field_mapping.get(MAPPING_CONF_SOURCE_FIELD_TYPE, "string")

            # 匿名化处理
            processing_logic = field_mapping.get(MAPPING_CONF_PROCESSING_LOGIC, "")
            processed_value = apply_processing_logic(source_value, processing_logic)

            # 枚举值转换
            processed_value = self.convert_enum_value(table_alias, source_field_name, processed_value)

            # 类型转换
            converted_value = convert_value_type(processed_value, target_field_type)

            processed_record[target_field_name] = converted_value

        return processed_record

    def convert_enum_value(self, table_alias: str = None,
                           source_field_name: str = None,
                           processed_value: Any = None,) -> Any:
        """
        转换枚举值

        Args:
            processed_value: 已处理的值
            table_alias: 表别名（作为模块名和类名）
            source_field_name: 源字段名（作为类内的元素名）

        Returns:
            转换后的值
        """
        # 如果提供了table_alias和source_field_name，则尝试从指定模块中获取枚举映射
        if table_alias and source_field_name:
            try:
                # 动态导入模块: src.eim.${table_alias}
                module_path = f"src.eim.{table_alias}"
                module = __import__(module_path, fromlist=[table_alias])

                # 获取模块下的类（类名与模块名相同）
                if hasattr(module, table_alias):
                    target_class = getattr(module, table_alias)

                    # 获取类下的source_field_name元素（应为dict类型）
                    if hasattr(target_class, source_field_name):
                        enum_dict = getattr(target_class, source_field_name)

                        # 确保是字典类型且包含processed_value键
                        if isinstance(enum_dict, dict) and processed_value in enum_dict:
                            return enum_dict[processed_value]
            except Exception as e:
                app_logger.warning(f"Failed to convert enum value using dynamic import: {str(e)}")
        # 如果映射中出现错误，则使用原值
        return processed_value

    async def save_to_csv(self, data: List[Dict], table_alias: str):
        """
        保存数据到CSV文件
        :param data: 数据列表
        :param table_alias: 表别名
        :return:
        """
        if not data:
            app_logger.warning(f"No data to save for table {table_alias}")
            return

        # 创建文件名
        file_name = f"{self._file_name}-{table_alias}.csv"
        file_path = os.path.join(os.getcwd(), "file", file_name)

        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        try:
            # 获取所有字段名
            fieldnames = set()
            for record in data:
                fieldnames.update(record.keys())
            fieldnames = sorted(list(fieldnames))

            # 写入CSV文件
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for record in data:
                    writer.writerow(record)

            app_logger.info(f"Saved {len(data)} records to {file_path}")

            # 注意：上传COS逻辑已移到process_mapping_config方法中，此处只负责保存文件

        except Exception as e:
            app_logger.error(f"Failed to save data to CSV for {table_alias}: {str(e)}")
            raise
        return file_path, file_name

    async def push_data_to_cos(self, file_path: str, file_name: str, table_alias: str):
        """
        上传CSV文件到COS

        Args:
            file_path: 本地文件路径
            table_alias: 表别名
            file_name: 文件名
        """
        retry_count = 3
        result = False

        try:
            # 读取文件内容
            async with aiofiles.open(file_path, 'rb') as file:
                file_content = await file.read()
                file_length = len(file_content)
                app_logger.info(f"{file_name} length: {file_length}")

            # 创建multipart数据
            multipart_data = MultipartEncoder(
                fields={
                    'file': (file_name, file_content, 'text/csv')
                }
            )

            # 设置请求头
            headers = {'Content-Type': multipart_data.content_type}

            # 重试上传
            while not result and retry_count > 0:
                try:
                    response = await HttpUtil.post(
                        url=f"{self._cos_url}/Upload?key=PRM_{self._type}/{datetime.utcnow().strftime(self._date_format)}/{file_name}&cosInfoId={self._COSINFOWRITEID}",
                        data=multipart_data,
                        headers=headers
                    )

                    if response is not None:
                        app_logger.info(
                            f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] Upload file success. FileName:{file_name}")
                        result = True
                        break
                    else:
                        app_logger.warning(f"Upload attempt {4 - retry_count} failed. Retrying...")

                except Exception as ex:
                    self._message = str(ex)
                    app_logger.warning(
                        f"Upload attempt {4 - retry_count} failed with exception: {str(ex)}. Retrying...")

                retry_count -= 1

            # 处理结果
            if not result:
                error_msg = self._message or "Unknown error"
                app_logger.error(
                    f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] Upload file fail. FileName:{file_name}; message:{error_msg}")
                self._dim_html += f"<tr><td><b>【{table_alias}】Exception occur when pull data to cos</b></td><td>{error_msg}</td></tr>"
            else:
                self._dim_html += f"<tr><td><b>获取'{table_alias}'记录数</b></td><td>{file_length}</td></tr>"

        except Exception as e:
            app_logger.error(f"Error reading file {file_name}: {str(e)}")
            self._dim_html += f"<tr><td><b>【{table_alias}】Error reading file</b></td><td>{str(e)}</td></tr>"
        finally:
            # 清理临时文件
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    app_logger.info(f"Temporary file {file_path} deleted successfully")
            except Exception as e:
                app_logger.warning(f"Failed to delete temporary file {file_path}: {str(e)}")

    async def get_table_info(self, entity_name: str,
                             eq_parameters: Optional[Dict[str, object]] = None,
                             ne_parameters: Optional[Dict[str, object]] = None,
                             select_list: Optional[List[str]] = None,
                             add_modifiedon: bool = True,
                             is_digital_modified: bool = False) -> Optional[List[Dict]]:
        """
        获取源表信息
        """
        try:
            url = self.get_table_info_url(entity_name, eq_parameters, ne_parameters,
                                          select_list, add_modifiedon, is_digital_modified)
            app_logger.info(f"Fetching data from: {entity_name}, url: {url}")

            response_value = ""
            count = 3
            # Retry mechanism for fetching data
            while not response_value.strip() and count > 0:
                try:
                    headers = get_prm_headers(self._prm_access_token)
                    response_value = await self._http_client.execute_async(url, "GET", headers=headers)
                except Exception as e:
                    app_logger.warning(f"Request failed, retry count: {count}, error msg: {str(e)}")
                count -= 1

                if not response_value:
                    app_logger.warning(f"获取数据失败：{entity_name}")
                    self._dim_html += f"<tr><b>【{entity_name}】获取数据失败</b></tr>"
                    return None

                # Parse JSON response
                key_value_pairs = json.loads(response_value)
                value = key_value_pairs.get("value", [])

                # Handle pagination if nextLink exists
                if ADMIN_DATA_NEXT_PAGE_FLAG in key_value_pairs:
                    app_logger.info(f"获取{entity_name}数据超过五千条，分批读取")
                    next_data = await self.get_next_link_info(
                        key_value_pairs[ADMIN_DATA_NEXT_PAGE_FLAG], dict)
                    if next_data:
                        value.extend(next_data)

                if not value or len(value) <= 0:
                    self._dim_html += f"<tr><b>【{entity_name}】记录数为0</b></tr>"
                    self._message = f"{entity_name} count is 0"
                    return None

                app_logger.info(f"获取{entity_name}成功,数量：{len(value)}")
                return list(value)

        except Exception as e:
            app_logger.warning(f"Exception error: {str(e)}")
            return None

    async def get_next_link_info(self, url: str, type_class: type) -> Optional[List[Dict]]:
        """
        获取下一页数据
        """
        try:
            response_value = ''
            count = 3

            # Retry mechanism for fetching data
            while not response_value.strip() and count > 0:
                try:
                    headers = self.get_prm_headers()
                    response_value = await self._http_client.execute_async(url, "GET", headers=headers)
                except Exception as e:
                    app_logger.warning(f"Request failed, retry count: {count}, error msg: {str(e)}")
                count -= 1

                if not response_value:
                    app_logger.warning(f"获取大批次数据失败")
                    self._dim_html += f'<tr><b>获取大批次数据失败</b></tr>'
                    return None

                # Parse JSON response
                key_value_pairs = json.loads(response_value)
                value = key_value_pairs.get("value", [])

                # Check for next link and recursively fetch more data
                if ADMIN_DATA_NEXT_PAGE_FLAG in key_value_pairs:
                    next_link = key_value_pairs[ADMIN_DATA_NEXT_PAGE_FLAG]
                    app_logger.info(f"获取数据超过五千条，分批读取")
                    next_values = await self.get_next_link_info(next_link, type_class)
                    if next_values:
                        value.extend(next_values)

                return value

        except Exception as e:
            app_logger.error(f"Exception error: {e}")
            return None

    def operation_table_url(self, table_name: str) -> str:
        """
        Generate the URL for accessing a specific table in the API.

        Args:
            table_name (str): Name of the table/entity

        Returns:
            str: Complete URL for the table access
            :param table_name:
        """
        return f"{self._prm_url}api/data/v9.1/{table_name}s"

    def get_table_info_url(self, entity_name, eq_parameters=None, ne_parameters=None, select_list=None,
                           add_modifiedon=True, is_digital_modified=False):
        """
        Generate URL for fetching table information with various query parameters

        Args:
            entity_name (str): Name of the entity/table
            eq_parameters (dict): Equality parameters for filtering
            ne_parameters (dict): Non-equality parameters for filtering
            select_list (list): List of fields to select
            add_modifiedon (bool): Whether to add modifiedon filter
            is_digital_modified (bool): Whether to use digital modified field

        Returns:
            str: Complete URL with all parameters
        """
        # Generate base URL for the table
        url = operation_table_url(self._prm_url, entity_name)

        # Add query parameters
        url = generator_parameter_url(url, eq_parameters, ne_parameters, select_list)

        # Convert to lowercase
        url = url.lower()

        # Add modifiedon rule if needed
        modifiedon_value = self._modifiedon_data_number if add_modifiedon else 0
        url = add_modifiedon_rule(url, modifiedon_value, self._type, is_digital_modified)

        return url




