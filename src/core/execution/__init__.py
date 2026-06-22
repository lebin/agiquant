#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/__init__.py

"""
交易执行模块 - 按需导出，不自动加载第三方依赖

设计原则（核心）：
1. 只导出核心基础类（BaseExecutor、ExecutorFactory）
2. 第三方执行器（tqsdk、gm、ctp 等）不在 __init__ 中导入
3. 所有第三方执行器由 ExecutorFactory 在首次调用时动态加载
4. 确保系统启动时不依赖第三方交易 SDK

注意：
- myquant_executor.py（掘金量化 gm token）由工厂懒加载
- 所有执行器在首次调用时才进行认证
"""

# ==================== 核心基础类 ====================
from .base_executor import BaseExecutor
from .executor_factory import ExecutorFactory, executor_factory
from .order_monitor import OrderMonitor
from .batch_order_executor import BatchOrderExecutor

# ==================== 导出列表 ====================
__all__ = [
    'BaseExecutor',
    'ExecutorFactory',
    'executor_factory',
    'OrderMonitor',
    'BatchOrderExecutor',
]

# ==================== 注意 ====================
# 第三方交易执行器（TqSdk、CTP、xtquant、myquant 等）不在 __init__ 中导入
# 它们由 ExecutorFactory 在首次调用时自动加载
# 这样做确保数据库初始化等操作不依赖第三方包