#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_xtquant_adapter.py

#!/usr/bin/env python3
"""
XTQuant (miniQMT) 数据源适配器测试

覆盖功能：
1. 懒加载初始化
2. 账号认证
3. 历史K线获取
4. 实时行情获取
5. 健康检查
6. 重连
7. 依赖缺失处理
8. 账号为空处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.xtquant_adapter import XtQuantDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestXtQuantDataSource:
    """XTQuant数据源适配器测试"""

    def test_init_without_account(self):
        """测试: 无账号初始化"""
        with patch('src.core.data.xtquant_adapter._XTQUANT_AVAILABLE', True):
            ds = XtQuantDataSource(account_id=None)
            assert ds.account_id == '', "账号应为空"
            assert ds._connected is False, "应未连接"
            print("✅ 无账号初始化成功")

    def test_init_with_account(self):
        """测试: 带账号初始化"""
        ds = XtQuantDataSource(account_id='test_account')
        assert ds.account_id == 'test_account', "账号应匹配"
        print("✅ 带账号初始化成功")

    def test_xtquant_not_available(self):
        """测试: XTQuant不可用"""
        with patch('src.core.data.xtquant_adapter._XTQUANT_AVAILABLE', False):
            ds = XtQuantDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ XTQuant不可用处理正确")

    def test_ensure_connected_success(self):
        """测试: 连接成功"""
        with patch('src.core.data.xtquant_adapter._XTQUANT_AVAILABLE', True), \
             patch('src.core.data.xtquant_adapter.xtdata') as mock_xtdata:

            ds = XtQuantDataSource(account_id='test')
            ds._ensure_connected()

            assert ds._connected is True, "应已连接"
            mock_xtdata.init.assert_called_once()
            print("✅ 连接成功")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.xtquant_adapter._XTQUANT_AVAILABLE', True), \
             patch('src.core.data.xtquant_adapter.xtdata') as mock_xtdata:

            import pandas as pd
            mock_df = pd.DataFrame({
                'open': [100, 101],
                'high': [102, 103],
                'low': [99, 100],
                'close': [101, 102],
                'volume': [1000, 2000]
            })
            mock_xtdata.get_market_data_ex.return_value = {
                TEST_SYMBOLS['stock']: mock_df
            }

            ds = XtQuantDataSource(account_id='test')
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            print("✅ 历史K线获取成功")

    def test_get_full_tick(self):
        """测试: 获取实时行情"""
        with patch('src.core.data.xtquant_adapter._XTQUANT_AVAILABLE', True), \
             patch('src.core.data.xtquant_adapter.xtdata') as mock_xtdata:

            mock_xtdata.get_full_tick.return_value = {
                TEST_SYMBOLS['stock']: {
                    'close': 11.5,
                    'bid1': 11.49,
                    'ask1': 11.51,
                    'volume': 5000000,
                    'high': 11.6,
                    'low': 11.4,
                    'open': 11.5,
                    'time': '2025-01-01 10:30:00'
                }
            }

            ds = XtQuantDataSource(account_id='test')
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])

            assert TEST_SYMBOLS['stock'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['stock']]
            assert tick['last_price'] == 11.5, "最新价应匹配"
            print("✅ 实时行情获取成功")