# -*- coding: utf-8 -*-

import unittest
from datetime import datetime, timedelta
from src.util.unify_process_util import UnifyProcessUtil


class TestUnifyProcessUtil(unittest.TestCase):

    def test_date_malleablising_week_with_none_value(self):
        """测试输入为None的情况"""
        result = UnifyProcessUtil.date_malleablising_week(None)
        self.assertIsNone(result)

    def test_date_malleablising_week_with_min_datetime(self):
        """测试输入为datetime.min的情况"""
        result = UnifyProcessUtil.date_malleablising_week(datetime.min)
        self.assertEqual(result, datetime.min)

    def test_date_malleablising_week_without_polymerization(self):
        """测试is_polymerization_week为False的情况"""
        test_date = datetime(2023, 6, 15, 10, 30, 0)  # Thursday
        expected = test_date + timedelta(hours=8)
        result = UnifyProcessUtil.date_malleablising_week(test_date, False)
        self.assertEqual(result, expected)

    def test_date_malleablising_week_monday_start_same_month(self):
        """测试周一作为一周开始且在同一个月内的情况"""
        # 2023年6月15日是周四，周一应为6月12日
        test_date = datetime(2023, 6, 15, 10, 30, 0)
        expected = datetime(2023, 6, 12)  # 周一零点
        result = UnifyProcessUtil.date_malleablising_week(test_date)
        self.assertEqual(result, expected)

    def test_date_malleablising_week_monday_start_cross_month(self):
        """测试周一作为一周开始但跨月的情况"""
        # 2023年6月5日是周一，但如果是从5月29日开始的一周，则周一是5月29日
        # 这里我们测试6月1日（周四），其所在周的周一是5月29日，跨月了
        test_date = datetime(2023, 6, 1, 10, 30, 0)
        expected = datetime(2023, 6, 1)  # 返回当月第一天
        result = UnifyProcessUtil.date_malleablising_week(test_date)
        self.assertEqual(result, expected)


if __name__ == '__main__':
    unittest.main()
