#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_tiger_adapter.py

"""
老虎证券数据源适配器测试

覆盖功能：
1. 无凭证初始化
2. tiger_id + private_key认证
3. 历史K线获取
4. 实时行情获取
5. 健康检查
6. 重连
7. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.tiger_adapter import TigerDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestTigerDataSource:
    """老虎证券数据源适配器测试"""

    def test_init_without_credentials(self):
        """测试: 无凭证初始化"""
        with patch('src.core.data.tiger_adapter._TIGER_AVAILABLE', True):
            ds = TigerDataSource(tiger_id=None, private_key=None)
            assert ds.tiger_id == '', "tiger_id应为空"
            assert ds._connected is False, "应未连接"
            print("✅ 无凭证初始化成功")

    def test_init_with_credentials(self):
        """测试: 带凭证初始化"""
        ds = TigerDataSource(tiger_id='test_id', private_key='test_key')
        assert ds.tiger_id == 'test_id', "tiger_id应匹配"
        assert ds.private_key == 'test_key', "私钥应匹配"
        print("✅ 带凭证初始化成功")

    def test_tiger_not_available(self):
        """测试: tigeropen不可用"""
        with patch('src.core.data.tiger_adapter._TIGER_AVAILABLE', False):
            ds = TigerDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ tigeropen不可用处理正确")

    def test_ensure_connected_auth_failure(self):
        """测试: 认证失败"""
        with patch('src.core.data.tiger_adapter._TIGER_AVAILABLE', True), \
             patch('src.core.data.tiger_adapter.QuoteClient') as MockClient:

            MockClient.side_effect = Exception("认证失败")

            ds = TigerDataSource(tiger_id='test_id', private_key='test_key')
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "连接失败" in str(exc.value), "应提示连接失败"
            print("✅ 认证失败处理正确")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.tiger_adapter._TIGER_AVAILABLE', True), \
             patch('src.core.data.tiger_adapter.QuoteClient') as MockClient, \
             patch('src.core.data.tiger_adapter.BarPeriod') as MockBarPeriod, \
             patch('src.core.data.tiger_adapter.Market') as MockMarket:

            MockBarPeriod.DAY = 'day'
            MockMarket.US = 'US'

            mock_client = MagicMock()
            mock_bar = MagicMock()
            mock_bar.time = '2025-01-01'
            mock_bar.open = 100
            mock_bar.high = 102
            mock_bar.low = 99
            mock_bar.close = 101
            mock_bar.volume = 1000
            mock_client.get_bars.return_value = [mock_bar]
            MockClient.return_value = mock_client

            ds = TigerDataSource(tiger_id='test_id', private_key='test_key')
            ds._connected = True
            ds._client = mock_client
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 历史K线获取成功")

    def test_get_full_tick(self):
        """测试: 获取实时行情"""
        with patch('src.core.data.tiger_adapter._TIGER_AVAILABLE', True), \
             patch('src.core.data.tiger_adapter.QuoteClient') as MockClient:

            mock_client = MagicMock()
            mock_tick = MagicMock()
            mock_tick.price = 11.5
            mock_tick.ask_price = 11.51
            mock_tick.bid_price = 11.49
            mock_tick.volume = 5000000
            mock_tick.high = 11.6
            mock_tick.low = 11.4
            mock_tick.open = 11.5
            mock_tick.close = 11.5
            mock_tick.time = '2025-01-01 10:30:00'
            mock_client.get_trade_tick.return_value = [mock_tick]
            MockClient.return_value = mock_client

            ds = TigerDataSource(tiger_id='test_id', private_key='test_key')
            ds._connected = True
            ds._client = mock_client
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])

            assert TEST_SYMBOLS['stock'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['stock']]
            assert tick is not None, "行情数据不应为空"
            assert tick['last_price'] == 11.5, "最新价应匹配"
            print("✅ 实时行情获取成功")

    def test_check_health(self):
        """测试: 健康检查"""
        ds = TigerDataSource()
        assert ds.check_health() is False, "未连接时应返回False"
        print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.data.tiger_adapter._TIGER_AVAILABLE', True), \
             patch('src.core.data.tiger_adapter.QuoteClient') as MockClient:

            mock_client = MagicMock()
            MockClient.return_value = mock_client

            ds = TigerDataSource(tiger_id='test_id', private_key='test_key')
            ds._connected = True
            ds.reconnect()
            # 重连会先重置状态再调用 _ensure_connected 重新连接
            # mock 环境下连接成功，_connected 恢复为 True
            assert ds._connected is True, "重连后应恢复连接状态"
            print("✅ 重连成功")

    def test_detect_market(self):
        """测试: 市场类型检测"""
        ds = TigerDataSource()
        assert ds._detect_market('AAPL.US') is not None, "美股应被识别"
        assert ds._detect_market('0700.HK') is not None, "港股应被识别"
        assert ds._detect_market('000001.SZ') is not None, "A股应被识别"
        print("✅ 市场类型检测成功")