#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/__init__.py
"""
策略引擎模块
"""

from .signals import FuturesSignalDetector
from .signal_confirmer import SignalConfirmer
from .risk_manager import RiskManager
from .daily_risk_manager import DailyRiskManager
from .trade_engine import TradeEngine
from .auto_trader import AutoTrader
from .strategy_manager import StrategyManager
from .strategy_params import StrategyParamManager
from .base_strategy import BaseStrategy
from .plugin_manager import PluginManager
from .plugin_loader import PluginLoader

__all__ = [
    'FuturesSignalDetector',
    'SignalConfirmer',
    'RiskManager',
    'DailyRiskManager',
    'TradeEngine',
    'AutoTrader',
    'StrategyManager',
    'StrategyParamManager',
    'BaseStrategy',
    'PluginManager',
    'PluginLoader',
]