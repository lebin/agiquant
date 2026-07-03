#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/__init__.py

"""
工具模块

提供系统通用的工具函数和类：
1. logger: 日志系统（基于 loguru）
2. SymbolManager: 代码规范管理器
3. SymbolRegistry: 品种注册表（完整品种列表）
4. helpers: 通用辅助函数
5. HolidayManager: 节假日管理器（通用工具，各模块复用）
6. constants: 常量定义

设计原则：
- 所有工具模块不依赖任何第三方数据源 SDK
- 仅使用 Python 标准库和项目内部模块
"""

from .logger import logger
from .symbol_manager import SymbolManager
from .symbol_registry import SymbolRegistry, symbol_registry
from .helpers import (
    to_json_serializable,
    safe_divide,
    calculate_drawdown,
    calculate_sharpe_ratio,
)
from .holiday_fetcher import HolidayManager, holiday_manager, HolidayFetcher
from .constants import (
    MarketType,
    DataSourceType,
    DEFAULT_STRATEGY_PARAMS,
    TRADING_HOURS,
)

__all__ = [
    'logger',
    'SymbolManager',
    'SymbolRegistry',
    'symbol_registry',
    'to_json_serializable',
    'safe_divide',
    'calculate_drawdown',
    'calculate_sharpe_ratio',
    'HolidayManager', 'holiday_manager', 'HolidayFetcher',
    'MarketType',
    'DataSourceType',
    'DEFAULT_STRATEGY_PARAMS',
    'TRADING_HOURS',
]