#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/__init__.py

"""
数据源模块 - 按需导出，不自动加载第三方依赖

设计原则：
1. 只导出核心基础类（BaseDataSource、DataSourceFactory）
2. 第三方适配器（tqsdk、gm、ctp 等）不在 __init__ 中导入
3. 所有第三方适配器由 DataSourceFactory 在首次调用时动态加载
4. 确保数据库初始化等操作不依赖第三方包

注意：
- myquant_adapter.py（掘金量化 gm token 认证）由工厂懒加载
- joinquant_adapter.py（JoinQuant）由工厂懒加载
- ricequant_adapter.py（RiceQuant）由工厂懒加载

模拟数据源（simulated）：
- 完全自包含，无任何外部依赖
- 历史数据支持仿真加工（合规模式）
- 实时行情基于最后交易日仿真生成
"""

# ==================== 核心基础类 ====================
from .base_data_source import BaseDataSource
from .data_source_factory import DataSourceFactory, data_source_factory
from .data_source_health import DataSourceHealth

# ==================== 模拟数据源（无第三方依赖） ====================
from .simulated_adapter import SimulatedDataSource

# ==================== 模拟数据模块（无第三方依赖） ====================
from .simulated_data.data_loader import BuiltinDataLoader
from .simulated_data.data_simulator import KLineSimulator
from .simulated_data.data_generator import DataGenerator
from .simulated_data.data_writer import DataWriter
from .simulated_data.realtime_simulator import RealtimeSimulator

# ==================== 导出列表 ====================
__all__ = [
    # 核心
    'BaseDataSource',
    'DataSourceFactory',
    'data_source_factory',
    'DataSourceHealth',
    # 模拟数据源
    'SimulatedDataSource',
    'BuiltinDataLoader',
    'KLineSimulator',
    'DataGenerator',
    'DataWriter',
    'RealtimeSimulator',
]

# ==================== 注意 ====================
# 第三方数据源适配器（TqSdk、CTP、xtquant、myquant、joinquant、ricequant 等）
# 不在 __init__ 中导入，由 DataSourceFactory 在首次调用时自动加载
# 这样做确保数据库初始化等操作不依赖第三方包