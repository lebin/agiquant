#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/__init__.py
"""
数据源模块
"""

from .base_data_source import BaseDataSource
from .data_source_factory import DataSourceFactory
from .data_source_health import DataSourceHealth
from .builtin_adapter import BuiltinDataSource

# ==================== 内置数据模块 ====================
from .builtin_data.data_loader import BuiltinDataLoader
from .builtin_data.data_generator import DataGenerator
from .builtin_data.data_writer import DataWriter
from .builtin_data.realtime_fetcher import RealtimeFetcher
from .builtin_data.realtime_simulator import RealtimeSimulator

# ==================== 数据源适配器 ====================
from .tqsdk_adapter import TqSdkDataSource
from .xtquant_adapter import XtQuantDataSource
from .ctp_adapter import CTPDataSource
from .myquant_adapter import MyQuantDataSource
from .joinquant_adapter import JoinQuantDataSource
from .ricequant_adapter import RiceQuantDataSource
from .tushare_adapter import TushareDataSource
from .tickflow_adapter import TickFlowDataSource
from .tiger_adapter import TigerDataSource
from .futu_adapter import FutuDataSource
from .ib_adapter import IBDataSource
from .oes_adapter import OESAdapter

__all__ = [
    # 基类与工厂
    'BaseDataSource',
    'DataSourceFactory',
    'DataSourceHealth',
    # 内置数据源
    'BuiltinDataSource',
    'BuiltinDataLoader',
    'DataGenerator',
    'DataWriter',
    'RealtimeFetcher',
    'RealtimeSimulator',
    # 数据源适配器
    'TqSdkDataSource',
    'XtQuantDataSource',
    'CTPDataSource',
    'MyQuantDataSource',
    'JoinQuantDataSource',
    'RiceQuantDataSource',
    'TushareDataSource',
    'TickFlowDataSource',
    'TigerDataSource',
    'FutuDataSource',
    'IBDataSource',
    'OESAdapter',
]