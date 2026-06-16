#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/data/__init__.py
"""
数据源模块
"""

from .base_data_source import BaseDataSource
from .data_source_factory import DataSourceFactory
from .data_source_health import DataSourceHealth

# 数据源适配器
from .tqsdk_adapter import TqSdkDataSource
from .xtquant_adapter import XtQuantDataSource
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
    'BaseDataSource',
    'DataSourceFactory',
    'DataSourceHealth',
    'TqSdkDataSource',
    'XtQuantDataSource',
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