# -*- coding: utf-8 -*-
from loguru import logger
import sys
from pathlib import Path


def setup_logger():
    """配置日志系统"""
    # 创建日志目录
    log_dir = Path("log")
    log_dir.mkdir(exist_ok=True)

    # 移除默认的日志处理器
    logger.remove()

    # 添加控制台输出
    logger.add(
        sink=sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )

    # 添加文件输出，每天一个文件，保留7天
    logger.add(
        sink=log_dir / "app_{time:YYYY-MM-DD}.log",
        rotation="00:00",  # 每天午夜轮转
        retention="7 days",  # 保留7天
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        encoding="utf-8",
        level="DEBUG"
    )

    return logger


# 全局日志实例
app_logger = setup_logger()
app_logger.info("log system setup done.")