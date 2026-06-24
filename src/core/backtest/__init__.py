#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/__init__.py

"""
回测模块 - 按需导出

功能：
1. 事件驱动回测引擎
2. VectorBT 向量化回测
3. 回测对比分析
4. 滑点模型
5. 组合回测

设计原则：
- 不依赖任何第三方数据源 SDK
- 支持事件驱动和向量化两种回测模式
"""

from .vectorbt_runner import VectorBTRunner
from .slippage_model import DynamicSlippageModel
from .backtest_compare import BacktestCompare
from .data_loader import BacktestDataLoader
from .event_bus import EventBus, EventType, Event
from .bar_generator import BarGenerator, Bar
from .order_executor import OrderExecutor, OrderSide, OrderStatus, SimOrder
from .position_manager import PositionManager
from .event_driven_engine import EventDrivenEngine
from .portfolio_backtest import PortfolioBacktest

__all__ = [
    'VectorBTRunner',
    'DynamicSlippageModel',
    'BacktestCompare',
    'BacktestDataLoader',
    'EventBus',
    'EventType',
    'Event',
    'BarGenerator',
    'Bar',
    'OrderExecutor',
    'OrderSide',
    'OrderStatus',
    'SimOrder',
    'PositionManager',
    'EventDrivenEngine',
    'PortfolioBacktest',
]