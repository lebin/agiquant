#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/__init__.py
"""
核心业务模块
"""

from .account import AccountManager
from .data import *
from .execution import *
from .strategy import *
from .analysis import *
from .backtest import *
from .optimizer import *
from .ai import *
from .models import *
from .storage import *
from .utils import *
from .security import *
from .config import *

__all__ = [
    # account
    'AccountManager',
    # data
    'BaseDataSource',
    'DataSourceFactory',
    'DataSourceHealth',
    # execution
    'BaseExecutor',
    'ExecutorFactory',
    'OrderMonitor',
    'BatchOrderExecutor',
    # strategy
    'FuturesSignalDetector',
    'SignalConfirmer',
    'RiskManager',
    'DailyRiskManager',
    'TradeEngine',
    'AutoTrader',
    'StrategyManager',
    'StrategyParamManager',
    # analysis
    'PortfolioManager',
    'PerformanceAttribution',
    'ReportGenerator',
    # backtest
    'VectorBTRunner',
    'DynamicSlippageModel',
    'BacktestCompare',
    'BacktestDataLoader',
    # optimizer
    'StrategyOptimizer',
    # ai
    'BaseAIModel',
    'LSTMPredictor',
    # models
    'Order',
    'OrderSide',
    'OrderType',
    'OrderStatus',
    'Position',
    'TradingAccount',
    'AccountType',
    'AccountStatus',
    'TradingSignal',
    'SignalType',
    # storage
    'Database',
    # utils
    'logger',
    'SymbolManager',
    'to_json_serializable',
    'safe_divide',
    'calculate_drawdown',
    'calculate_sharpe_ratio',
    'HolidayFetcher',
    'MarketType',
    'DataSourceType',
    'DEFAULT_STRATEGY_PARAMS',
    'TRADING_HOURS',
    # security
    'EncryptionManager',
    'encryption_manager',
    # config
    'settings',
    'TradingHours',
    'ConfigCenter',
    'FeeCalculator',
    'FuturesConfigManager',
]