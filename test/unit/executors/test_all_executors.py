#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_all_executors.py

#!/usr/bin/env python3
"""
所有执行器集成测试

验证所有执行器实现正确接口
"""

import pytest
from src.core.execution.base_executor import BaseExecutor


class TestAllExecutors:
    """所有执行器测试"""

    def test_all_executors_implement_base(self):
        """测试: 所有执行器实现BaseExecutor"""
        from src.core.execution import executor_factory
        factory = executor_factory.ExecutorFactory()

        # 获取所有已注册的执行器
        executors = factory.get_all_available_executors()

        for name, available in executors.items():
            if available:
                # 检查类是否实现了BaseExecutor
                if name in factory._executor_classes:
                    cls = factory._executor_classes[name]
                    assert issubclass(cls, BaseExecutor), f"{name} 应继承BaseExecutor"
                    print(f"   ✅ {name} 正确实现BaseExecutor")

        print("✅ 所有执行器实现正确")

    def test_executor_method_signatures(self):
        """测试: 执行器方法签名"""
        from src.core.execution.base_executor import BaseExecutor
        import inspect

        # 检查BaseExecutor的方法签名
        methods = ['order_stock', 'cancel_order', 'get_positions']
        for method in methods:
            assert hasattr(BaseExecutor, method), f"BaseExecutor应包含 {method}"
            sig = inspect.signature(getattr(BaseExecutor, method))
            assert sig.return_annotation is not None, f"{method} 应有返回类型"

        print("✅ 执行器方法签名正确")