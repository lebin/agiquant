#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/__init__.py
"""
核心业务模块
"""

from src.core.account import AccountManager
from src.core.data import *
from src.core.execution import *
from src.core.strategy import *
from src.core.analysis import *
from src.core.backtest import *
from src.core.optimizer import *
from src.core.ai import *
from src.core.models import *
from src.core.storage import *
from src.core.utils import *
from src.core.security import *
from src.config import *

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
    'BaseStrategy',
    'PluginManager',
    'PluginLoader',
    # analysis
    'PortfolioManager',
    'PerformanceAttribution',
    'ReportGenerator',
    # backtest
    'VectorBTRunner',
    'DynamicSlippageModel',
    'BacktestCompare',
    'BacktestDataLoader',
    'EventDrivenEngine',
    'EventBus',
    'BarGenerator',
    'OrderExecutor',
    'PositionManager',
    'BacktestResult',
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