#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_utils.py

"""
工具函数单元测试

覆盖功能：
1. JSON序列化辅助（to_json_serializable）
2. 安全除法（safe_divide）
3. 最大回撤计算（calculate_drawdown）
4. 夏普比率计算（calculate_sharpe_ratio）
5. 常量定义（MarketType, DataSourceType）
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
from src.core.utils.helpers import (
    to_json_serializable,
    safe_divide,
    calculate_drawdown,
    calculate_sharpe_ratio,
)
from src.core.utils.constants import MarketType, DataSourceType


class TestUtils:
    """工具函数测试"""

    def test_to_json_serializable_datetime(self):
        """测试: datetime转换为ISO格式"""
        dt = datetime(2025, 1, 15, 10, 30, 0)
        result = to_json_serializable(dt)
        assert result == "2025-01-15T10:30:00", "datetime应转换为ISO格式"

    def test_to_json_serializable_pd_timestamp(self):
        """测试: pandas Timestamp转换为ISO格式字符串"""
        ts = pd.Timestamp("2025-01-15 10:30:00")
        result = to_json_serializable(ts)
        assert result == "2025-01-15T10:30:00", "Timestamp应转换为ISO格式字符串"

    def test_to_json_serializable_dataframe(self):
        """测试: DataFrame转换为记录列表"""
        df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
        result = to_json_serializable(df)
        assert result == [{"a": 1, "b": 3}, {"a": 2, "b": 4}], "DataFrame应转换为记录列表"

    def test_to_json_serializable_series(self):
        """测试: Series转换为字典"""
        s = pd.Series({"a": 1, "b": 2})
        result = to_json_serializable(s)
        assert result == {"a": 1, "b": 2}, "Series应转换为字典"

    def test_safe_divide_normal(self):
        """测试: 正常除法"""
        result = safe_divide(10, 2)
        assert result == 5.0, "10/2应为5"

    def test_safe_divide_by_zero(self):
        """测试: 除以零返回默认值"""
        result = safe_divide(10, 0, default=999)
        assert result == 999, "除以零应返回默认值"

    def test_safe_divide_by_zero_default_none(self):
        """测试: 除以零且未指定默认值"""
        result = safe_divide(10, 0)
        assert result == 0, "除以零应返回0"

    def test_calculate_drawdown_empty(self):
        """测试: 空序列的最大回撤"""
        result = calculate_drawdown(pd.Series())
        assert result == 0, "空序列回撤应为0"

    def test_calculate_drawdown_normal(self):
        """测试: 正常序列的最大回撤"""
        equity = pd.Series([100, 110, 95, 105, 90, 100])
        result = calculate_drawdown(equity)
        assert result < 0, "回撤应为负值"
        # 最大回撤: 从110跌到90 = -18.18%
        assert result == pytest.approx(-0.1818, rel=1e-3)

    def test_calculate_sharpe_ratio_empty(self):
        """测试: 空序列的夏普比率"""
        result = calculate_sharpe_ratio(pd.Series())
        assert result == 0, "空序列夏普比率为0"

    def test_calculate_sharpe_ratio_normal(self):
        """测试: 正常序列的夏普比率"""
        returns = pd.Series(np.random.normal(0.0005, 0.01, 252))
        result = calculate_sharpe_ratio(returns)
        assert result >= 0, "夏普比率应>=0"
        # 年化夏普应在合理范围（通常0-3之间）
        assert result < 5, "夏普比率应在合理范围"

    def test_market_type_enum(self):
        """测试: 市场类型枚举"""
        assert MarketType.STOCK.value == "stock"
        assert MarketType.FUTURES.value == "futures"
        assert MarketType.FUND.value == "fund"
        assert MarketType.INDEX.value == "index"
        assert MarketType.OPTION.value == "option"

    def test_data_source_type_enum(self):
        """测试: 数据源类型枚举"""
        assert DataSourceType.TQSDK.value == "tqsdk"
        assert DataSourceType.XTQUANT.value == "xtquant"
        assert DataSourceType.MYQUANT.value == "myquant"
        assert DataSourceType.TUSHARE.value == "tushare"
        assert DataSourceType.JOINQUANT.value == "joinquant"
        assert DataSourceType.TIGER.value == "tiger"
        assert DataSourceType.FUTU.value == "futu"
        assert DataSourceType.IB.value == "ib"
        assert DataSourceType.CTP.value == "ctp"
        assert DataSourceType.BUILTIN.value == "builtin"