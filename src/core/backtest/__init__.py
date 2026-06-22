#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/__init__.py

"""
回测模块 - 按需导出
"""

from .vectorbt_runner import VectorBTRunner
from .slippage_model import DynamicSlippageModel
from .backtest_compare import BacktestCompare
from .data_loader import BacktestDataLoader
from .event_bus import EventBus, EventType, Event
from .bar_generator import BarGenerator
from .order_executor import OrderExecutor
from .position_manager import PositionManager
from .event_driven_engine import EventDrivenEngine

__all__ = [
    'VectorBTRunner',
    'DynamicSlippageModel',
    'BacktestCompare',
    'BacktestDataLoader',
    'EventBus',
    'EventType',
    'Event',
    'BarGenerator',
    'OrderExecutor',
    'PositionManager',
    'EventDrivenEngine',
]