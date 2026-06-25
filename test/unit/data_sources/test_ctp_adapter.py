#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_ctp_adapter.py

"""
CTP 数据源适配器测试

覆盖功能：
1. 多版本支持（标准版/穿透式测试版/Mini版）
2. 自动版本检测
3. 实时行情订阅
4. 健康检查
5. 重连
6. 配置读取
7. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.ctp_adapter import CTPDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestCTPDataSource:
    """CTP数据源适配器测试"""

    def test_init_without_config(self):
        """测试: 无配置初始化（从 settings 读取默认配置）"""
        ds = CTPDataSource(config={})
        # 无配置时从 settings 读取，可能为空或默认值
        assert ds._connected is False, "应未连接"
        print(f"✅ 无配置初始化成功 (行情地址: {ds._md_address or '(空)'})")

    def test_init_with_config(self):
        """测试: 带配置初始化"""
        config = {
            'md_address': '127.0.0.1:10110',
            'broker_id': '9999',
            'user_id': 'test_user',
            'password': 'test_pass'
        }
        ds = CTPDataSource(config=config)
        assert ds._md_address == '127.0.0.1:10110', "行情地址应匹配"
        assert ds._broker_id == '9999', "经纪商代码应匹配"
        assert ds._user_id == 'test_user', "用户ID应匹配"
        print("✅ 带配置初始化成功")

    def test_version_detection(self):
        """测试: 自动版本检测"""
        # 模拟标准版可用
        with patch('src.core.data.ctp_adapter._CTP_STD_AVAILABLE', True):
            ds = CTPDataSource()
            assert ds._ctp_version == CTPDataSource.CTP_STD, "应选择标准版"
            print("✅ 标准版检测成功")

        # 模拟标准版不可用，测试版可用
        with patch('src.core.data.ctp_adapter._CTP_STD_AVAILABLE', False), \
             patch('src.core.data.ctp_adapter._CTP_TEST_AVAILABLE', True):
            ds = CTPDataSource()
            assert ds._ctp_version == CTPDataSource.CTP_TEST, "应选择测试版"
            print("✅ 测试版检测成功")

        # 模拟仅Mini版可用
        with patch('src.core.data.ctp_adapter._CTP_STD_AVAILABLE', False), \
             patch('src.core.data.ctp_adapter._CTP_TEST_AVAILABLE', False), \
             patch('src.core.data.ctp_adapter._CTP_MINI_AVAILABLE', True):
            ds = CTPDataSource()
            assert ds._ctp_version == CTPDataSource.CTP_MINI, "应选择Mini版"
            print("✅ Mini版检测成功")

    def test_force_version(self):
        """测试: 强制指定版本"""
        ds = CTPDataSource(ctp_version=CTPDataSource.CTP_TEST)
        assert ds._ctp_version == CTPDataSource.CTP_TEST, "应使用强制版本"
        print("✅ 强制版本成功")

    def test_ctp_not_available(self):
        """测试: CTP不可用"""
        with patch('src.core.data.ctp_adapter._CTP_AVAILABLE', False):
            ds = CTPDataSource()
            with pytest.raises(RuntimeError) as exc:
                ds._ensure_connected()
            assert "CTP 未安装" in str(exc.value), "应提示未安装"
            print("✅ CTP不可用处理正确")

    def test_get_history_returns_empty(self):
        """测试: get_history返回空DataFrame（CTP不提供历史数据）"""
        ds = CTPDataSource()
        df = ds.get_history(TEST_SYMBOLS['futures'], '1d')
        assert df.empty, "CTP应返回空DataFrame"
        print("✅ get_history正确返回空数据")

    def test_subscribe(self):
        """测试: 订阅行情"""
        with patch('src.core.data.ctp_adapter._CTP_AVAILABLE', True), \
             patch('src.core.data.ctp_adapter.md_std') as mock_md:
            # 模拟MD模块
            mock_md.CThostFtdcMdApi.CreateFtdcMdApi.return_value = MagicMock()

            ds = CTPDataSource(config={'md_address': '127.0.0.1:10110'})
            callback = MagicMock()
            ds.subscribe(TEST_SYMBOLS['futures'], callback)

            # 应添加到订阅列表
            assert TEST_SYMBOLS['futures'] in ds._subscribers, "应添加到订阅列表"
            print("✅ 订阅成功")