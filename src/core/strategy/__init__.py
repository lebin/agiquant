#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/__init__.py

"""
策略引擎模块 - 按需导出，不自动加载第三方依赖

设计原则（核心）：
1. 只导出核心策略组件（信号检测、风控、策略管理器等）
2. 策略插件（strategies/ 目录）由 PluginLoader 在首次调用时自动加载
3. 确保系统启动时不依赖策略插件代码

注意：
- 策略插件（strategies/ 目录下的文件）由 PluginLoader 在首次调用时自动加载
- 所有策略必须继承 BaseStrategy
"""

# ==================== 核心策略组件 ====================
from .signals import FuturesSignalDetector
from .signal_confirmer import SignalConfirmer
from .risk_manager import RiskManager
from .daily_risk_manager import DailyRiskManager
from .trade_engine import TradeEngine
from .auto_trader import AutoTrader
from .strategy_manager import StrategyManager
from .strategy_params import StrategyParamManager
from .strategy_ensemble import StrategyEnsemble, EnsembleMode

# ==================== 策略插件系统 ====================
from .base_strategy import BaseStrategy
from .plugin_loader import PluginLoader, plugin_loader
from .plugin_manager import PluginManager, plugin_manager
from .hot_loader import HotStrategyLoader

# ==================== 导出列表 ====================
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
    'PluginLoader',
    'plugin_loader',
    'PluginManager',
    'plugin_manager',
    'StrategyEnsemble',
    'EnsembleMode',
    'HotStrategyLoader',
]

# ==================== 注意 ====================
# 策略插件（strategies/ 目录下的文件）由 PluginLoader 在首次调用时自动加载
# 这样做确保数据库初始化等操作不依赖策略插件代码