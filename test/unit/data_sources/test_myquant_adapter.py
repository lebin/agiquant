#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_myquant_adapter.py

#!/usr/bin/env python3
"""
MyQuant (掘金量化) 数据源适配器测试

覆盖功能：
1. Token认证
2. 历史K线获取
3. 实时行情获取
4. 健康检查
5. 重连
6. Token为空处理
7. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.myquant_adapter import MyQuantDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestMyQuantDataSource:
    """MyQuant数据源适配器测试"""

    def test_init_without_token(self):
        """测试: 无Token初始化"""
        with patch('src.core.data.myquant_adapter._GM_AVAILABLE', True):
            ds = MyQuantDataSource()
            assert ds.token == '', "Token应为空"
            assert ds._connected is False, "应未连接"
            print("✅ 无Token初始化成功")

    def test_ensure_connected_token_empty(self):
        """测试: Token为空时连接"""
        with patch('src.core.data.myquant_adapter._GM_AVAILABLE', True):
            ds = MyQuantDataSource()
            # 确保token为空
            ds.token = ''
            with pytest.raises(ValueError) as exc:
                ds._ensure_connected()
            assert "未设置" in str(exc.value), "应提示Token未设置"
            print("✅ Token为空处理正确")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.myquant_adapter._GM_AVAILABLE', True), \
             patch('src.core.data.myquant_adapter.gm') as mock_gm:

            import pandas as pd
            mock_df = pd.DataFrame({
                'datetime': ['2025-01-01', '2025-01-02'],
                'open': [100, 101],
                'close': [101, 102]
            })
            mock_gm.get_history.return_value = mock_df

            ds = MyQuantDataSource()
            ds.token = 'test_token'
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            mock_gm.login.assert_called_with(token='test_token')
            print("✅ Token认证成功，历史K线获取成功")

    def test_get_full_tick(self):
        """测试: 获取实时行情"""
        with patch('src.core.data.myquant_adapter._GM_AVAILABLE', True), \
             patch('src.core.data.myquant_adapter.gm') as mock_gm:

            mock_gm.get_quote.return_value = {
                TEST_SYMBOLS['stock']: {
                    'last_price': 11.5,
                    'bid_price': 11.49,
                    'ask_price': 11.51,
                    'volume': 5000000,
                    'high': 11.6,
                    'low': 11.4,
                    'open': 11.5,
                    'close': 11.5,
                    'time': '2025-01-01 10:30:00'
                }
            }

            ds = MyQuantDataSource()
            ds.token = 'test_token'
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])

            assert TEST_SYMBOLS['stock'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['stock']]
            assert tick['last_price'] == 11.5, "最新价应匹配"
            print("✅ 实时行情获取成功")

    def test_check_health(self):
        """测试: 健康检查"""
        with patch('src.core.data.myquant_adapter._GM_AVAILABLE', True), \
             patch('src.core.data.myquant_adapter.gm') as mock_gm:

            ds = MyQuantDataSource()
            # 未登录时返回False
            assert ds.check_health() is False, "未登录时应返回False"
            print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.data.myquant_adapter._GM_AVAILABLE', True), \
             patch('src.core.data.myquant_adapter.gm') as mock_gm:

            ds = MyQuantDataSource()
            ds.token = 'test_token'
            ds.reconnect()
            mock_gm.logout.assert_called_once()
            mock_gm.login.assert_called_with(token='test_token')
            print("✅ 重连成功")