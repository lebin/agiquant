#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_futu_adapter.py

"""
富途证券数据源适配器测试

覆盖功能：
1. 无配置初始化
2. host + port认证
3. 历史K线获取
4. 实时行情获取
5. 健康检查
6. 重连
7. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.futu_adapter import FutuDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestFutuDataSource:
    """富途证券数据源适配器测试"""

    def test_init_without_config(self):
        """测试: 无配置初始化（使用默认参数）"""
        with patch('src.core.data.futu_adapter._FUTU_AVAILABLE', True):
            ds = FutuDataSource()
            assert ds.host == '127.0.0.1', "host应为默认值"
            assert ds.port == 11111, "port应为默认值"
            assert ds._connected is False, "应未连接"
            print("✅ 无配置初始化成功")

    def test_init_with_config(self):
        """测试: 带配置初始化"""
        ds = FutuDataSource(host='192.168.1.100', port=22222)
        assert ds.host == '192.168.1.100', "host应匹配"
        assert ds.port == 22222, "port应匹配"
        print("✅ 带配置初始化成功")

    def test_futu_not_available(self):
        """测试: futu-api不可用"""
        with patch('src.core.data.futu_adapter._FUTU_AVAILABLE', False):
            ds = FutuDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ futu-api不可用处理正确")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.futu_adapter._FUTU_AVAILABLE', True), \
             patch('src.core.data.futu_adapter.OpenQuoteContext') as MockContext:

            mock_ctx = MagicMock()
            mock_data = MagicMock()
            mock_data.to_pd.return_value = MagicMock()
            mock_ctx.request_history_kline.return_value = (0, mock_data)
            MockContext.return_value = mock_ctx

            ds = FutuDataSource()
            ds._connected = True
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert df is not None, "应返回DataFrame"
            print("✅ 历史K线获取成功")

    def test_to_futu_code(self):
        """测试: 代码格式转换"""
        ds = FutuDataSource()
        assert ds._to_futu_code('AAPL.US') == 'US.AAPL', "美股格式应正确"
        assert ds._to_futu_code('0700.HK') == 'HK.0700', "港股格式应正确"
        assert ds._to_futu_code('000001.SZ') == 'SZ.000001', "深股格式应正确"
        assert ds._to_futu_code('600000.SH') == 'SH.600000', "沪股格式应正确"
        print("✅ 代码格式转换成功")

    def test_check_health(self):
        """测试: 健康检查"""
        ds = FutuDataSource()
        assert ds.check_health() is False, "未连接时应返回False"
        print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连（断开后重新建立连接）"""
        with patch('src.core.data.futu_adapter._FUTU_AVAILABLE', True), \
             patch('src.core.data.futu_adapter.OpenQuoteContext') as MockContext:

            ds = FutuDataSource()
            ds._connected = True
            ds.reconnect()
            # reconnect 先重置连接再重新连接，最终应处于已连接状态
            assert ds._connected is True, "重连后应重新建立连接"
            print("✅ 重连成功")