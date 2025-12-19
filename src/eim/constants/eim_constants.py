# -*- coding: utf-8 -*-

"""
常量类
@author Dongxu Zhao
"""

# Environment key constants
DEFAULT_ENV_KEY = "ASPNETCORE_ENVIRONMENT"
DEFAULT_ENV = "dev"

# PRM Type constants
PRM_TYPE = "PRM_TYPE"
PRM_TYPE_AD = "AD"
PRM_TYPE_DB = "DB"
PRM_TYPE_RZ = "RZ"
PRM_TYPE_RD = "RD"
PRM_TYPE_AFI = "AFI"

# COS Info ID constants
COS_INFO_ID = "COS_INFO_ID"
DEFAULT_COS_INFO_ID = "default_cos_info_id"

# Modified on data number constants
MODIFIED_ON_DATA_NUMBER = "MODIFIED_ON_DATA_NUMBER"
DEFAULT_MODIFIED_ON = "1"

ADMIN_DATA_MODIFIED_ON = 'modifiedon'

# 读取admin数据时，判断是否还有下一页的标识
ADMIN_DATA_NEXT_PAGE_FLAG = "@odata.nextLink"


# 匿名化处理逻辑定义
# 原始数据+随机盐 SHA 256  单向摘要
ANONYMIZE_SHA256_WITH_SALT = "SHA256_WITH_SALT"

# 时间：聚合到周一(跨月场合为当月1号)，时分置为0
ANONYMIZE_AGG_WEEK_MONDAY = "AGG_TIME_V1"

# 体重：聚合到范围（<15 KG，15-29 KG，30-59 KG，>=60 KG）
ANONYMIZE_AGG_WEIGHT = "AGG_WEIGHT_V1"

# 年龄：聚合到范围(0~6岁，6-11岁，12-17 岁，18~34岁，35~54岁 , >=55岁)
ANONYMIZE_AGG_AGE = "AGG_AGE_V1"

# Mapping_conf配置文件中key的常量定义
MAPPING_CONF_TABLE_ALIAS = "table_alias"
MAPPING_CONF_JOIN_FIELD = "join_field"
MAPPING_CONF_PLATFORM_SOURCE_TABLE = "platform_source_table"
MAPPING_CONF_PRM_SOURCE_TABLE = "prm_source_table"
MAPPING_CONF_PLATFORM_FIELDS_MAPPING = "platform_fields_mapping"
MAPPING_CONF_PRM_FIELDS_MAPPING = "prm_fields_mapping"
MAPPING_CONF_SOURCE_FIELD_NAME = "source_field_name"
MAPPING_CONF_TARGET_FIELD_NAME = "target_field_name"
MAPPING_CONF_SOURCE_FIELD_TYPE = "source_field_type"
MAPPING_CONF_TARGET_FIELD_TYPE = "target_field_type"
MAPPING_CONF_PROCESSING_LOGIC = "processing_logic"


