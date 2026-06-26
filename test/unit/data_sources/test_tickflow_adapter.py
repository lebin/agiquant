#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_tickflow_adapter.py

"""
TickFlow 数据源适配器测试

覆盖功能：
1. 无API Key初始化（免费模式）
2. API Key认证（完整模式）
3. 历史K线获取
4. 实时行情获取（完整模式）
5. 健康检查
6. 重连
7. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.tickflow_adapter import TickFlowDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestTickFlowDataSource:
    """TickFlow数据源适配器测试"""

    def test_init_without_api_key(self):
        """测试: 无API Key初始化（免费模式）"""
        with patch('src.core.data.tickflow_adapter._TICKFLOW_AVAILABLE', True):
            ds = TickFlowDataSource(api_key=None)
            assert ds._is_free_mode is True, "应为免费模式"
            assert ds._connected is False, "应未连接"
            print("✅ 无API Key初始化成功")

    def test_init_with_api_key(self):
        """测试: 带API Key初始化（完整模式）"""
        ds = TickFlowDataSource(api_key='test_api_key')
        assert ds._is_free_mode is False, "应为完整模式"
        assert ds.api_key == 'test_api_key', "API Key应匹配"
        print("✅ 带API Key初始化成功")

    def test_tickflow_not_available(self):
        """测试: tickflow不可用"""
        with patch('src.core.data.tickflow_adapter._TICKFLOW_AVAILABLE', False):
            ds = TickFlowDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ tickflow不可用处理正确")

    def test_get_history_free_mode(self):
        """测试: 免费模式获取历史K线"""
        with patch('src.core.data.tickflow_adapter._TICKFLOW_AVAILABLE', True), \
             patch('src.core.data.tickflow_adapter.TickFlowClient') as MockClient:

            mock_client = MagicMock()
            mock_client.get_kline.return_value = [
                {'time': '2025-01-01', 'open': 100, 'high': 102, 'low': 99, 'close': 101, 'volume': 1000}
            ]
            MockClient.return_value = mock_client

            ds = TickFlowDataSource(api_key=None)
            ds._connected = True
            ds._client = mock_client
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 免费模式历史K线获取成功")
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 免费模式历史K线获取成功")

    def test_get_full_tick_free_mode_unsupported(self):
        """测试: 免费模式不支持实时行情"""
        ds = TickFlowDataSource(api_key=None)
        result = ds.get_full_tick([TEST_SYMBOLS['stock']])
        assert TEST_SYMBOLS['stock'] in result, "应包含品种"
        assert result[TEST_SYMBOLS['stock']] is None, "免费模式应不支持实时行情"
        print("✅ 免费模式实时行情不支持处理正确")

    def test_get_full_tick_full_mode(self):
        """测试: 完整模式获取实时行情"""
        with patch('src.core.data.tickflow_adapter._TICKFLOW_AVAILABLE', True), \
             patch('src.core.data.tickflow_adapter.TickFlowClient') as MockClient:

            mock_client = MagicMock()
            mock_client.get_quote.return_value = {
                'last': 11.5, 'bid': 11.49, 'ask': 11.51,
                'volume': 5000000, 'high': 11.6, 'low': 11.4,
                'open': 11.5, 'close': 11.5, 'time': '2025-01-01 10:30:00'
            }
            MockClient.return_value = mock_client

            ds = TickFlowDataSource(api_key='test_key')
            ds._connected = True
            ds._client = mock_client
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])

            assert TEST_SYMBOLS['stock'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['stock']]
            assert tick is not None, "行情数据不应为空"
            assert tick['last_price'] == 11.5, "最新价应匹配"
            print("✅ 完整模式实时行情获取成功")

    def test_check_health(self):
        """测试: 健康检查"""
        ds = TickFlowDataSource()
        assert ds.check_health() is False, "未连接时应返回False"
        print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.data.tickflow_adapter._TICKFLOW_AVAILABLE', True), \
             patch('src.core.data.tickflow_adapter.TickFlowClient') as MockClient:

            mock_client = MagicMock()
            MockClient.return_value = mock_client

            ds = TickFlowDataSource(api_key='test_key')
            ds._connected = True
            ds.reconnect()
            # 重连会先重置状态再调用 _ensure_connected 重新连接
            # mock 环境下连接成功，_connected 恢复为 True
            assert ds._connected is True, "重连后应恢复连接状态"
            print("✅ 重连成功")