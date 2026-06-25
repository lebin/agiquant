#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_akshare_adapter.py

#!/usr/bin/env python3
"""
AKShare 数据源适配器测试

覆盖功能：
1. 无认证初始化
2. 股票历史K线
3. 期货历史K线
4. 实时行情
5. 数据标准化
6. 健康检查
7. 重连
8. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.akshare_adapter import AKShareDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestAKShareDataSource:
    """AKShare数据源适配器测试"""

    def test_init(self):
        """测试: 初始化"""
        ds = AKShareDataSource()
        assert ds._connected is False, "应未连接"
        print("✅ 初始化成功")

    def test_get_history_stock(self):
        """测试: 获取股票历史K线"""
        with patch('src.core.data.akshare_adapter._AKSHARE_AVAILABLE', True), \
             patch('src.core.data.akshare_adapter.ak') as mock_ak:

            import pandas as pd
            mock_df = pd.DataFrame({
                '日期': ['2025-01-01', '2025-01-02'],
                '开盘': [10, 10.5],
                '最高': [10.5, 11],
                '最低': [9.8, 10.2],
                '收盘': [10.3, 10.8],
                '成交量': [1000000, 1500000]
            })
            mock_ak.stock_zh_a_hist.return_value = mock_df

            ds = AKShareDataSource()
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 股票历史K线获取成功")

    def test_get_history_futures(self):
        """测试: 获取期货历史K线"""
        with patch('src.core.data.akshare_adapter._AKSHARE_AVAILABLE', True), \
             patch('src.core.data.akshare_adapter.ak') as mock_ak:

            import pandas as pd
            mock_df = pd.DataFrame({
                'datetime': ['2025-01-01', '2025-01-02'],
                'open': [3800, 3820],
                'high': [3850, 3860],
                'low': [3790, 3810],
                'close': [3840, 3845],
                'volume': [100000, 120000]
            })
            mock_ak.futures_sina.return_value = mock_df

            ds = AKShareDataSource()
            df = ds.get_history(TEST_SYMBOLS['futures'], '1d')

            assert not df.empty, "K线数据不应为空"
            print("✅ 期货历史K线获取成功")

    def test_get_full_tick_stock(self):
        """测试: 获取股票实时行情"""
        with patch('src.core.data.akshare_adapter._AKSHARE_AVAILABLE', True), \
             patch('src.core.data.akshare_adapter.ak') as mock_ak:

            import pandas as pd
            mock_df = pd.DataFrame({
                '代码': ['000001'],
                '最新价': [11.5],
                '开盘价': [11.4],
                '最高价': [11.6],
                '最低价': [11.3],
                '成交量': [5000000],
                '成交额': [57500000],
                '涨跌幅': [1.2],
                '买一价': [11.49],
                '卖一价': [11.51]
            })
            mock_ak.stock_zh_a_spot.return_value = mock_df

            ds = AKShareDataSource()
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])

            assert TEST_SYMBOLS['stock'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['stock']]
            assert tick['last_price'] == 11.5, "最新价应匹配"
            print("✅ 股票实时行情获取成功")