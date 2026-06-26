#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_joinquant_adapter.py

"""
JoinQuant 数据源适配器测试

覆盖功能：
1. 无认证初始化
2. username+password认证
3. 历史K线获取
4. 实时行情（不支持）
5. 健康检查
6. 重连
7. 依赖缺失处理
8. 代码格式转换
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.joinquant_adapter import JoinQuantDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestJoinQuantDataSource:
    """JoinQuant数据源适配器测试"""

    def test_init_without_credentials(self):
        """测试: 无凭证初始化"""
        with patch('src.core.data.joinquant_adapter._JQDATA_AVAILABLE', True):
            ds = JoinQuantDataSource(username=None, password=None)
            assert ds.username == '', "用户名应为空"
            assert ds.password == '', "密码应为空"
            assert ds._connected is False, "应未连接"
            print("✅ 无凭证初始化成功")

    def test_init_with_credentials(self):
        """测试: 带凭证初始化"""
        ds = JoinQuantDataSource(username='test_user', password='test_pass')
        assert ds.username == 'test_user', "用户名应匹配"
        assert ds.password == 'test_pass', "密码应匹配"
        print("✅ 带凭证初始化成功")

    def test_jqdatasdk_not_available(self):
        """测试: jqdatasdk不可用"""
        with patch('src.core.data.joinquant_adapter._JQDATA_AVAILABLE', False):
            ds = JoinQuantDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ jqdatasdk不可用处理正确")

    def test_ensure_connected_auth_failure(self):
        """测试: 认证失败"""
        with patch('src.core.data.joinquant_adapter._JQDATA_AVAILABLE', True), \
             patch('src.core.data.joinquant_adapter.jqdata') as mock_jqdata:

            mock_jqdata.auth.side_effect = Exception("认证失败")

            ds = JoinQuantDataSource(username='test', password='test')
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "认证失败" in str(exc.value), "应提示认证失败"
            print("✅ 认证失败处理正确")

    def test_get_history(self):
        """测试: 获取历史K线"""
        with patch('src.core.data.joinquant_adapter._JQDATA_AVAILABLE', True), \
             patch('src.core.data.joinquant_adapter.jqdata') as mock_jqdata:

            import pandas as pd
            mock_df = pd.DataFrame({
                'open': [100, 101],
                'high': [102, 103],
                'low': [99, 100],
                'close': [101, 102],
                'volume': [1000, 2000]
            })
            mock_jqdata.get_price.return_value = mock_df

            ds = JoinQuantDataSource(username='test', password='test')
            # 模拟认证成功
            ds._connected = True
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            assert 'close' in df.columns, "应包含close列"
            print("✅ 历史K线获取成功")

    def test_get_full_tick_unsupported(self):
        """测试: 实时行情（JoinQuant不支持）"""
        ds = JoinQuantDataSource()
        result = ds.get_full_tick([TEST_SYMBOLS['stock']])
        assert TEST_SYMBOLS['stock'] in result, "应包含品种"
        assert result[TEST_SYMBOLS['stock']] is None, "JoinQuant不支持实时行情"
        print("✅ 实时行情不支持处理正确")

    def test_check_health(self):
        """测试: 健康检查"""
        ds = JoinQuantDataSource()
        # 未连接时应返回False
        assert ds.check_health() is False, "未连接时应返回False"
        print("✅ 健康检查正确")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.data.joinquant_adapter._JQDATA_AVAILABLE', True), \
             patch('src.core.data.joinquant_adapter.jqdata') as mock_jqdata:

            mock_jqdata.auth.return_value = True

            ds = JoinQuantDataSource(username='test', password='test')
            ds._connected = True
            ds.reconnect()
            # 重连会先重置状态再调用 _ensure_connected 重新认证
            # mock 环境下认证成功，_connected 恢复为 True
            assert ds._connected is True, "重连后应恢复连接状态"
            print("✅ 重连成功")

    def test_to_jq_code(self):
        """测试: 代码格式转换"""
        ds = JoinQuantDataSource()
        # 深圳股票
        result = ds._to_jq_code('000001.SZ')
        assert result == '000001.XSHE', "深圳股票应转换为XSHE格式"
        # 上海股票
        result = ds._to_jq_code('600000.SH')
        assert result == '600000.XSHG', "上海股票应转换为XSHG格式"
        print("✅ 代码格式转换成功")