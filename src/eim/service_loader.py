# -*- coding: utf-8 -*-
# 根据配置文件构造不同PRM系统的处理器
import json

from src.eim.data_logic_executor import DataLogicExecutor
from src.util.http_util import HttpUtil
from src.util.logger_config import app_logger


# 认证并获取访问令牌
async def get_prm_access_token(config):
    token_url = config["PrmHttpProvider"]["tokenUrl"]
    client_id = config["PrmHttpProvider"]["Client_ID"]
    client_secret = config["PrmHttpProvider"]["Client_Secret"]

    # 使用现有HttpUtil发送POST请求获取令牌
    auth_data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": config["PrmHttpProvider"]["grant_type"]
    }

    response = await HttpUtil.post(token_url, data=auth_data)
    return response


# 调用样例：发送PRM API请求
async def call_prm_api(endpoint, access_token, config):
    base_url = config["PrmHttpProvider"]["Scope"]  # 或其他baseUrl
    url = f"{base_url}{endpoint}"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    # 根据需要使用HttpUtil.get()或HttpUtil.post()
    return await HttpUtil.get(url, headers=headers)


async def build_data_logic_executor(prm_type: str, config: dict, app_mapping_conf_list: list):
    """
    构建DataLogicExecutor实例
    其中会维护各种上下文信息；若信息更多，后面可封装独立的Context实体

    Args:
        prm_type: PRM类型
        config: 配置字典

    Returns:
        DataLogicExecutor实例

    Raises:
        Exception: 当无法获取访问令牌时
    """
    try:
        # 获取PRM访问令牌
        token_response = await get_prm_access_token(config)
        if not token_response:
            raise Exception("Failed to obtain PRM access token")

        # 解析令牌响应（假设是JSON格式）
        token_data = json.loads(token_response)
        access_token = token_data.get("access_token")

        if not access_token:
            raise Exception("Access token not found in response")

        # 构造DataLogicExecutor实例
        executor = DataLogicExecutor()
        # TODO 检查必须参数赋值
        executor._type = prm_type
        executor._prm_access_token = access_token
        executor.prm_url = config["PrmHttpProvider"]["Scope"]
        executor.cos_url = config.get("CosBaseUrl", "")
        executor._modifiedon_data_number = config.get("ModifiedOnDataNumber", 1)
        executor._mapping_conf_list = app_mapping_conf_list

        return executor

    except Exception as e:
        app_logger.warning(f"Error building DataLogicExecutor: {str(e)}")
        raise e
