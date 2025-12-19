# -*- coding: utf-8 -*-
"""
@author: Dongxu Zhao
@date: Created on 2025/12/10

"""
import datetime
import time

DEFAULT_DATE_FORMAT = "%Y-%m-%d %H"  # separate date and hour by space
DATE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
DATE_HOUR_COMPACT_FORMAT = "%Y%m%d%H"
DATE_COMPACT_FORMAT = "%Y%m%d"
DATE_COMPACT_FORMAT2 = "%Y-%m-%d"
DATE_TIME_FORMAT_LINED = "%Y-%m-%d_%H-%M-%S"
CUR_HOUR_FORMAT = "%H"


class DateUtil:

    @staticmethod
    def get_date_by_timestamp(timestamp, date_format=DATE_COMPACT_FORMAT2) -> str:
        """
        根据毫秒时间戳获取日期
        :param timestamp: 毫秒时间戳
        :param date_format: 输出日期格式，默认："%Y-%m-%d"
        :return:
        """
        return DateUtil.timestamp_to_str(timestamp, date_format=date_format)

    @staticmethod
    def get_current_date() -> str:
        """
        获取当前日期，格式："%Y%m%d"
        :param self:
        :return:
        """
        return DateUtil.timestamp_to_str(DateUtil.get_current_timestamp(), date_format=DATE_COMPACT_FORMAT)

    @staticmethod
    def get_current_timestamp():
        return int(datetime.datetime.now().timestamp() * 1000)

    @staticmethod
    def get_current_datetime():
        return datetime.datetime.now()

    @staticmethod
    def timestamp_to_str(timestamp, date_format=DEFAULT_DATE_FORMAT):
        tuple_time = time.localtime(round(timestamp / 1000))
        standard_date = time.strftime(date_format, tuple_time)
        return standard_date

    @staticmethod
    def get_n_day_before_str(n, current_date=datetime.datetime.today(), format=DATE_COMPACT_FORMAT):
        # 计算 n 天前的日期
        past_date = current_date - datetime.timedelta(days=n)

        # 将日期格式化为字符串
        past_date_str = past_date.strftime(format)
        return past_date_str

    @staticmethod
    def get_week_first(date_str: str, date_format=DATE_COMPACT_FORMAT,
                       res_date_format=DATE_COMPACT_FORMAT):
        """
        获取日期所在周周一的日期
        :param res_date_format: 返回日期格式
        :param date_str: 日期字符串
        :param date_format: 日期格式
        :return: 周一所在日期
        """
        date = datetime.datetime.strptime(date_str, date_format)
        monday = date - datetime.timedelta(days=date.weekday())
        return monday.strftime(res_date_format)

    @staticmethod
    def get_current_hour():
        # 获取当前时间
        current_time = datetime.datetime.now()
        # 从当前时间中提取小时
        return int(current_time.hour)

    @staticmethod
    def get_curr_hour_of_day():
        """
        获取当前时间的小时数
        :return: 当前时间所在小时数（当天零点的小时数为int(0))
        """
        return datetime.datetime.now().hour
