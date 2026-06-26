#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_tqsdk_adapter.py

#!/usr/bin/env python3
"""
TqSdk 数据源适配器测试

覆盖功能：
1. 懒加载初始化
2. 认证（username+password）
3. 模拟/实盘模式切换
4. 历史K线获取（各周期）
5. 实时行情获取
6. 健康检查
7. 重连
8. 认证失败处理
9. 依赖缺失处理
"""

import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from src.core.data.tqsdk_adapter import TqSdkDataSource
from test.fixtures.test_data import TEST_SYMBOLS, TEST_DATE_RANGE


class TestTqSdkDataSource:
    """TqSdk数据源适配器测试"""

    def test_init_without_credentials(self):
        """测试: 无凭证初始化"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True):
            ds = TqSdkDataSource(username='', password='')
            # 空字符串也会触发从 settings 读取，这是预期行为
            assert ds._connected is False, "应未连接"
            print("✅ 无凭证初始化成功")

    def test_init_with_credentials(self):
        """测试: 带凭证初始化"""
        ds = TqSdkDataSource(username='test_user', password='test_pass')
        assert ds.username == 'test_user', "用户名应匹配"
        assert ds.password == 'test_pass', "密码应匹配"
        print("✅ 带凭证初始化成功")

    def test_sim_mode_default(self):
        """测试: 默认模拟模式"""
        ds = TqSdkDataSource()
        assert ds.sim_mode is True, "默认应为模拟模式"
        print("✅ 模拟模式默认正确")

    def test_real_mode(self):
        """测试: 实盘模式"""
        # 需要提供 username/password 以避免从 settings 读取覆盖
        ds = TqSdkDataSource(username='test_user', password='test_pass', sim_mode=False, account_id='real_account')
        assert ds.sim_mode is False, "应为实盘模式"
        assert ds.account_id == 'real_account', "账户ID应匹配"
        print("✅ 实盘模式配置成功")

    def test_tqsdk_not_available(self):
        """测试: TqSdk不可用"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', False):
            ds = TqSdkDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ TqSdk不可用处理正确")

    def test_ensure_connected_success(self):
        """测试: 连接成功"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True), \
             patch('src.core.data.tqsdk_adapter.TqApi') as MockTqApi, \
             patch('src.core.data.tqsdk_adapter.TqAuth') as MockTqAuth:

            mock_api = MagicMock()
            MockTqApi.return_value = mock_api

            ds = TqSdkDataSource(username='test', password='test')
            ds._ensure_connected()

            assert ds._connected is True, "应已连接"
            MockTqApi.assert_called_once()
            print("✅ 连接成功")

    def test_ensure_connected_auth_failure(self):
        """测试: 认证失败"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True), \
             patch('src.core.data.tqsdk_adapter.TqApi') as MockTqApi:

            MockTqApi.side_effect = Exception("认证失败")

            ds = TqSdkDataSource(username='test', password='test')
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "认证失败" in str(exc.value), "应提示认证失败"
            print("✅ 认证失败处理正确")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True), \
             patch('src.core.data.tqsdk_adapter.TqApi') as MockTqApi:

            mock_api = MagicMock()
            mock_kline = MagicMock()
            mock_kline.to_df.return_value = pd.DataFrame({
                'open': [100, 101],
                'high': [102, 103],
                'low': [99, 100],
                'close': [101, 102],
                'volume': [1000, 2000]
            })
            mock_api.get_kline.return_value = mock_kline
            MockTqApi.return_value = mock_api

            ds = TqSdkDataSource(username='test', password='test')
            df = ds.get_history(TEST_SYMBOLS['futures'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 历史K线获取成功")

    def test_get_history_with_date_range(self):
        """测试: 按日期范围获取历史K线"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True), \
             patch('src.core.data.tqsdk_adapter.TqApi') as MockTqApi:

            mock_api = MagicMock()
            mock_kline = MagicMock()
            mock_kline.to_df.return_value = pd.DataFrame({
                'open': [100, 101, 102],
                'close': [101, 102, 103]
            })
            mock_api.get_kline.return_value = mock_kline
            MockTqApi.return_value = mock_api

            ds = TqSdkDataSource(username='test', password='test')
            df = ds.get_history(
                TEST_SYMBOLS['futures'],
                '1d',
                start_time=TEST_DATE_RANGE['start'],
                end_time=TEST_DATE_RANGE['end']
            )

            assert not df.empty, "K线数据不应为空"
            print("✅ 日期范围查询成功")

    def test_get_full_tick(self):
        """测试: 获取实时行情"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True), \
             patch('src.core.data.tqsdk_adapter.TqApi') as MockTqApi:

            mock_api = MagicMock()
            mock_quote = MagicMock()
            mock_quote.last_price = 3850.0
            mock_quote.bid_price = 3849.0
            mock_quote.ask_price = 3851.0
            mock_quote.volume = 125000
            mock_quote.datetime = MagicMock()
            mock_quote.datetime.isoformat.return_value = '2025-01-01T10:30:00'
            mock_api.get_quote.return_value = mock_quote
            MockTqApi.return_value = mock_api

            ds = TqSdkDataSource(username='test', password='test')
            result = ds.get_full_tick([TEST_SYMBOLS['futures']])

            assert TEST_SYMBOLS['futures'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['futures']]
            assert tick['last_price'] == 3850.0, "最新价应匹配"
            print("✅ 实时行情获取成功")

    def test_check_health(self):
        """测试: 健康检查"""
        ds = TqSdkDataSource()
        # 未连接时应返回False
        assert ds.check_health() is False, "未连接时应返回False"
        print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.data.tqsdk_adapter._TQSDK_AVAILABLE', True), \
             patch('src.core.data.tqsdk_adapter.TqApi') as MockTqApi:

            mock_api = MagicMock()
            MockTqApi.return_value = mock_api

            ds = TqSdkDataSource(username='test', password='test')
            ds.reconnect()
            assert ds._connected is True, "重连后应连接"
            print("✅ 重连成功")