#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/__init__.py

"""
数据源模块 - 按需导出，不自动加载第三方依赖
"""

# ==================== 核心基础类 ====================
from .base_data_source import BaseDataSource
from .data_source_factory import DataSourceFactory, data_source_factory
from .data_source_health import DataSourceHealth

# ==================== 内置数据源（无第三方依赖） ====================
from .builtin_adapter import BuiltinDataSource

# ==================== 内置数据模块（无第三方依赖） ====================
from .builtin_data.data_loader import BuiltinDataLoader
from .builtin_data.data_generator import DataGenerator
from .builtin_data.data_writer import DataWriter
from .builtin_data.realtime_fetcher import RealtimeFetcher
from .builtin_data.realtime_simulator import RealtimeSimulator

# ==================== 导出列表 ====================
__all__ = [
    # 核心
    'BaseDataSource',
    'DataSourceFactory',
    'data_source_factory',
    'DataSourceHealth',
    # 内置数据源
    'BuiltinDataSource',
    'BuiltinDataLoader',
    'DataGenerator',
    'DataWriter',
    'RealtimeFetcher',
    'RealtimeSimulator',
]

# ==================== 注意 ====================
# 第三方数据源适配器（TqSdk、CTP、xtquant 等）不在 __init__ 中导入
# 它们由 DataSourceFactory 在首次调用时自动加载
# 这样做确保数据库初始化等操作不依赖第三方包