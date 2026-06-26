#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_ricequant_adapter.py

"""
RiceQuant 数据源适配器测试

覆盖功能：
1. 无认证初始化
2. License认证
3. 历史K线获取
4. 实时行情获取
5. 健康检查
6. 重连
7. 依赖缺失处理
8. 代码格式转换
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.ricequant_adapter import RiceQuantDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestRiceQuantDataSource:
    """RiceQuant数据源适配器测试"""

    def test_init_without_license(self):
        """测试: 无License初始化"""
        with patch('src.core.data.ricequant_adapter._RQDATA_AVAILABLE', True):
            ds = RiceQuantDataSource(license_path=None)
            assert ds.license_path == '', "License路径应为空"
            assert ds._connected is False, "应未连接"
            print("✅ 无License初始化成功")

    def test_init_with_license(self):
        """测试: 带License初始化"""
        ds = RiceQuantDataSource(license_path='/path/to/license.lic')
        assert ds.license_path == '/path/to/license.lic', "License路径应匹配"
        print("✅ 带License初始化成功")

    def test_rqdatac_not_available(self):
        """测试: rqdatac不可用"""
        with patch('src.core.data.ricequant_adapter._RQDATA_AVAILABLE', False):
            ds = RiceQuantDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ rqdatac不可用处理正确")

    def test_ensure_connected_auth_failure(self):
        """测试: 认证失败"""
        with patch('src.core.data.ricequant_adapter._RQDATA_AVAILABLE', True), \
             patch('src.core.data.ricequant_adapter.rqdatac') as mock_rqdatac:

            mock_rqdatac.init.side_effect = Exception("认证失败")

            ds = RiceQuantDataSource(license_path='/path/to/license.lic')
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "认证失败" in str(exc.value), "应提示认证失败"
            print("✅ 认证失败处理正确")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.ricequant_adapter._RQDATA_AVAILABLE', True), \
             patch('src.core.data.ricequant_adapter.rqdatac') as mock_rqdatac:

            import pandas as pd
            mock_df = pd.DataFrame({
                'open': [100, 101],
                'high': [102, 103],
                'low': [99, 100],
                'close': [101, 102],
                'volume': [1000, 2000]
            })
            mock_rqdatac.get_price.return_value = mock_df

            ds = RiceQuantDataSource(license_path='/path/to/license.lic')
            ds._connected = True
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 历史K线获取成功")

    def test_get_full_tick(self):
        """测试: 获取实时行情"""
        with patch('src.core.data.ricequant_adapter._RQDATA_AVAILABLE', True), \
             patch('src.core.data.ricequant_adapter.rqdatac') as mock_rqdatac:

            mock_rqdatac.get_tick.return_value = {
                'last_price': 11.5,
                'bid1': 11.49,
                'ask1': 11.51,
                'volume': 5000000,
                'high': 11.6,
                'low': 11.4,
                'open': 11.5,
                'close': 11.5,
                'time': '2025-01-01 10:30:00'
            }

            ds = RiceQuantDataSource(license_path='/path/to/license.lic')
            ds._connected = True
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])

            assert TEST_SYMBOLS['stock'] in result, "应包含品种"
            tick = result[TEST_SYMBOLS['stock']]
            assert tick is not None, "行情数据不应为空"
            assert tick['last_price'] == 11.5, "最新价应匹配"
            print("✅ 实时行情获取成功")

    def test_check_health(self):
        """测试: 健康检查"""
        ds = RiceQuantDataSource()
        # 未连接时应返回False
        assert ds.check_health() is False, "未连接时应返回False"
        print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.data.ricequant_adapter._RQDATA_AVAILABLE', True), \
             patch('src.core.data.ricequant_adapter.rqdatac') as mock_rqdatac:

            mock_rqdatac.init.return_value = True

            ds = RiceQuantDataSource(license_path='/path/to/license.lic')
            ds._connected = True
            ds.reconnect()
            # 重连会先重置状态再调用 _ensure_connected 重新连接
            # mock 环境下连接成功，_connected 恢复为 True
            assert ds._connected is True, "重连后应恢复连接状态"
            print("✅ 重连成功")

    def test_to_rq_code(self):
        """测试: 代码格式转换"""
        ds = RiceQuantDataSource()
        # 深圳股票
        result = ds._to_rq_code('000001.SZ')
        assert result == '000001.XSHE', "深圳股票应转换为XSHE格式"
        # 上海股票
        result = ds._to_rq_code('600000.SH')
        assert result == '600000.XSHG', "上海股票应转换为XSHG格式"
        print("✅ 代码格式转换成功")