#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_factory.py

"""
数据源工厂测试

覆盖功能：
1. 注册模拟数据源
2. 懒加载第三方适配器
3. 自动回退到模拟数据源
4. 获取所有可用数据源
5. 按品种路由
6. 配置中心集成
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.data_source_factory import DataSourceFactory
from src.core.data.simulated_adapter import SimulatedDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestDataSourceFactory:
    """数据源工厂测试"""

    def test_singleton(self):
        """测试: 单例模式"""
        factory1 = DataSourceFactory()
        factory2 = DataSourceFactory()
        assert factory1 is factory2, "应为同一实例"
        print("✅ 单例模式正常")

    def test_simulated_registered(self):
        """测试: 模拟数据源已注册"""
        factory = DataSourceFactory()
        assert 'simulated' in factory._source_classes, "模拟数据源应已注册"
        assert factory._source_classes['simulated'] == SimulatedDataSource, "应为SimulatedDataSource"
        print("✅ 模拟数据源已注册")

    def test_get_simulated_source(self):
        """测试: 获取模拟数据源"""
        factory = DataSourceFactory()
        source = factory.get_data_source(TEST_SYMBOLS['futures'])
        assert isinstance(source, SimulatedDataSource), "应返回模拟数据源"
        print("✅ 获取模拟数据源成功")

    def test_get_all_available_sources(self):
        """测试: 获取所有可用数据源（第三方适配器可用性检测）"""
        factory = DataSourceFactory()
        sources = factory.get_all_available_sources()
        # get_all_available_sources 返回 {'builtin': True} + 第三方适配器可用性
        assert 'builtin' in sources, "应包含内置数据源"
        assert sources['builtin'] is True, "内置数据源应可用"
        assert isinstance(sources, dict), "应返回字典"
        print(f"✅ 获取所有可用数据源: {len(sources)} 个")

    def test_lazy_load_adapter(self):
        """测试: 懒加载适配器"""
        factory = DataSourceFactory()

        # 模拟适配器未加载
        with patch.object(factory, '_source_classes', {'simulated': SimulatedDataSource}):
            with patch('builtins.__import__') as mock_import:
                mock_module = MagicMock()
                mock_adapter_class = MagicMock()
                mock_module.MyQuantDataSource = mock_adapter_class
                mock_import.return_value = mock_module

                # 触发加载
                factory._ensure_adapter_loaded('myquant')
                assert 'myquant' in factory._source_classes, "适配器应已加载"
                print("✅ 懒加载适配器成功")

    def test_fallback_to_simulated(self):
        """测试: 回退到模拟数据源"""
        factory = DataSourceFactory()

        # 模拟配置中心返回不可用的数据源
        with patch('src.config.config_center.ConfigCenter.get_data_source') as mock_get:
            mock_get.return_value = 'unavailable_source'

            # 确保不可用源不在_source_classes中
            with patch.object(factory, '_source_classes', {'simulated': SimulatedDataSource}):
                source = factory.get_data_source(TEST_SYMBOLS['futures'])
                assert isinstance(source, SimulatedDataSource), "应回退到模拟数据源"
                print("✅ 自动回退到模拟数据源成功")