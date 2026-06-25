#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_executor_factory.py

#!/usr/bin/env python3
"""
执行器工厂测试

覆盖功能：
1. 懒加载执行器
2. 按品种路由
3. 配置中心集成
4. 获取所有可用执行器
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.executor_factory import ExecutorFactory
from test.fixtures.test_data import TEST_SYMBOLS


class TestExecutorFactory:
    """执行器工厂测试"""

    def test_singleton(self):
        """测试: 单例模式"""
        factory1 = ExecutorFactory()
        factory2 = ExecutorFactory()
        assert factory1 is factory2, "应为同一实例"
        print("✅ 单例模式正常")

    def test_get_all_available_executors(self):
        """测试: 获取所有可用执行器"""
        factory = ExecutorFactory()
        executors = factory.get_all_available_executors()
        assert 'tqsdk' in executors or 'ctp' in executors, "应包含执行器"
        print(f"✅ 获取所有可用执行器: {len(executors)} 个")

    def test_get_executor_from_config(self):
        """测试: 从配置获取执行器"""
        factory = ExecutorFactory()

        with patch('src.config.config_center.ConfigCenter.get_trading_source') as mock_get:
            mock_get.return_value = 'tqsdk'

            with patch.object(factory, '_executor_classes', {'tqsdk': MagicMock()}):
                with patch.object(factory, '_get_executor') as mock_get_executor:
                    mock_executor = MagicMock()
                    mock_get_executor.return_value = mock_executor

                    executor = factory.get_executor(TEST_SYMBOLS['futures'])
                    assert executor is not None, "应返回执行器"
                    print("✅ 从配置获取执行器成功")

    def test_lazy_load_executor(self):
        """测试: 懒加载执行器"""
        factory = ExecutorFactory()

        with patch.object(factory, '_executor_classes', {}):
            with patch('src.core.execution.executor_factory.__import__') as mock_import:
                mock_module = MagicMock()
                mock_executor_class = MagicMock()
                mock_module.MyQuantExecutor = mock_executor_class
                mock_import.return_value = mock_module

                factory._ensure_executor_loaded('myquant')
                assert 'myquant' in factory._executor_classes, "执行器应已加载"
                print("✅ 懒加载执行器成功")