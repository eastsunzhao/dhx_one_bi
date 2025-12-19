# -*- coding: utf-8 -*-
# 入口程序
# author: Dongxu Zhao
# date: 2025/12/10

import json
import os
from pathlib import Path

from src.eim.constants.eim_constants import PRM_TYPE, PRM_TYPE_AD, DEFAULT_ENV_KEY, DEFAULT_ENV
from src.eim.service_loader import build_data_logic_executor
from src.util.logger_config import app_logger


def load_sys_conf(env: str) -> dict:
    """根据环境加载配置文件"""
    config_file = f"conf/application-{env.lower()}.json"
    config_path = Path(config_file)

    if not config_path.exists():
        raise FileNotFoundError(f"No configuration files found: {config_file}")

    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_mapping_conf(prm_type: str) -> list:
    """加载mapping_conf文件"""
    # 查找并加载所有mapping_conf_*.json文件
    config_file_path = f"src/appconf/{prm_type}"
    pattern = os.path.join(config_file_path, "mapping_conf*.json")
    import glob
    config_files = glob.glob(pattern)

    if not config_files:
        app_logger.error(f"No mapping_conf files found in {config_file_path}")
        return []

    mapping_conf_list = []
    for file in config_files:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                mapping_conf = json.load(f)
                mapping_conf_list.append(mapping_conf)
            app_logger.info(f"Loaded mapping config: {file}")
        except Exception as e:
            app_logger.error(f"Failed to load mapping config {file}: {str(e)}")
    app_logger.info(f"Loaded {len(mapping_conf_list)} mapping_conf files.")
    return mapping_conf_list


async def main():
    """主程序入口"""
    try:
        app_logger.info("Application Start...")
        # 根据环境变量加载配置，默认加载dev
        env = os.getenv(DEFAULT_ENV_KEY, DEFAULT_ENV)
        app_logger.info(f"Loading config: conf/application-{env.lower()}.json")
        # 根据PRM类型执行不同的业务逻辑
        prm_type = os.getenv(PRM_TYPE, PRM_TYPE_AD).upper()
        # 加载配置
        sys_config = load_sys_conf(env)
        if not sys_config:
            app_logger.error("No configuration files found.")
            return
        app_mapping_conf_list = load_mapping_conf(prm_type)
        if not app_mapping_conf_list:
            app_logger.error("No mapping_conf files found.")
            return

        app_logger.info(f"PRM Type: {prm_type}")
        executor = await build_data_logic_executor(prm_type, sys_config, app_mapping_conf_list)
        await executor.execute()

    except Exception as ex:
        app_logger.warning("Application error: ", json.dumps(str(ex)))
        SystemExit(1)
    finally:
        app_logger.info("Application End.")


if __name__ == "__main__":
    main()
