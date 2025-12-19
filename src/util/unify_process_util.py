# -*- coding: utf-8 -*-
import hashlib
import secrets
import string
from datetime import datetime, timedelta


class UnifyProcessUtil:
    """
    公共处理工具类
    比如某些匿名化处理
    """

    @staticmethod
    def date_malleablising_week(value, is_polymerization_week=True):
        """
        Adjusts a datetime value to the start of its week or month.

        Args:
            value: A datetime object or None
            is_polymerization_week: Boolean flag for polymerization mode

        Returns:
            Adjusted datetime or None
        """
        # Return original value if it's None or min datetime
        if value is None or value == datetime.min:
            return value
        elif not is_polymerization_week:
            # Add 8 hours if not in polymerization mode
            return value + timedelta(hours=8)

        # Add 8 hours to the datetime
        dt = value + timedelta(hours=8)

        # Calculate the start of the week (Monday-based)
        day_of_week = dt.weekday()  # Monday=0, Sunday=6
        # No conversion needed - Monday is already 0
        start_week = dt - timedelta(days=day_of_week)

        # Return either week start or first day of month
        if start_week.month == dt.month:
            return start_week.replace(hour=0, minute=0, second=0, microsecond=0)
        else:
            return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    @staticmethod
    def aggregate_weight_to_range_v1(value):
        """
        体重聚合：聚合到范围（<15 KG，15-29 KG，30-59 KG，>=60 KG）
        :param value: 浮点类型，小数点后1位
        :return: 聚合后的范围值，字符串类型
        """
        value = round(value, 1)
        if value < 15:
            return "<15 KG"
        elif value < 30:
            return "15-29 KG"
        elif value < 60:
            return "30-59 KG"
        else:
            return ">=60 KG"

    @staticmethod
    def aggregate_age_to_range_v1(value):
        """
        年龄聚合：聚合到范围(0~6岁，6-11岁，12-17 岁，18~34岁，35~54岁 , >=55岁)
        :param value: 整数类型
        :return: 聚合后的范围值，字符串类型
        """
        if value < 6:
            return "<0~6岁"
        elif value < 12:
            return "6-11岁"
        elif value < 18:
            return "12-17 岁"
        elif value < 35:
            return "18~34岁"
        elif value < 55:
            return "35~54岁"
        else:
            return ">=55岁"

    @staticmethod
    def generate_salt(length: int = 16) -> str:
        """
        生成随机盐值

        Args:
            length (int): 盐值长度，默认16位

        Returns:
            str: 随机盐值
        """
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    @staticmethod
    def sha256_with_salt(data: str, salt: str = None) -> tuple[str, str]:
        """
        对原始数据加上随机盐进行SHA-256单向摘要

        Args:
            data (str): 原始数据
            salt (str, optional): 盐值，如果不提供则自动生成

        Returns:
            tuple[str, str]: (摘要值, 盐值)
        """
        if salt is None:
            salt = UnifyProcessUtil.generate_salt()

        # 将原始数据与盐值组合
        combined_data = f"{data}{salt}"

        # 创建SHA-256哈希对象
        sha256_hash = hashlib.sha256()

        # 更新哈希对象
        sha256_hash.update(combined_data.encode('utf-8'))

        # 获取十六进制摘要
        digest = sha256_hash.hexdigest()

        return digest, salt

    @staticmethod
    def verify_sha256_with_salt(data: str, salt: str, expected_digest: str) -> bool:
        """
        验证数据与盐值的SHA-256摘要是否匹配

        Args:
            data (str): 原始数据
            salt (str): 盐值
            expected_digest (str): 期望的摘要值

        Returns:
            bool: 是否匹配
        """
        actual_digest, _ = UnifyProcessUtil.sha256_with_salt(data, salt)
        return actual_digest == expected_digest
