#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/__init__.py

"""
核心业务模块

设计原则：
1. 只导入纯净的核心基础模块（不依赖第三方数据源和交易接口）
2. 业务模块（data、execution、strategy 等）通过懒加载函数按需导入
3. 数据库初始化不加载任何第三方依赖
4. 使用者无需手动 import 业务模块，调用懒加载函数即可自动加载

注意：
- 所有第三方适配器（tqsdk、gm、ctp 等）不在 __init__ 中导入
- 它们由对应的工厂类在首次调用时动态加载
- 这样确保系统启动时不会因为缺少第三方包而失败
"""

# ==================== 核心基础模块（纯净，无第三方依赖） ====================
from src.core.storage import db_manager
from src.core.models import (
    Order,
    OrderSide,
    OrderType,
    OrderStatus,
    Position,
    PositionDirection,
    TradingAccount,
    AccountType,
    AccountStatus,
    TradingSignal,
    SignalType,
    SignalAction,
)
from src.core.utils import (
    logger,
    SymbolManager,
    to_json_serializable,
    safe_divide,
    calculate_drawdown,
    calculate_sharpe_ratio,
    HolidayFetcher,
    MarketType,
    DataSourceType,
    DEFAULT_STRATEGY_PARAMS,
    TRADING_HOURS,
)
from src.core.security import encryption_manager
from src.core.account import AccountManager

# ==================== 导出核心组件 ====================
__all__ = [
    # storage
    'db_manager',
    # models
    'Order',
    'OrderSide',
    'OrderType',
    'OrderStatus',
    'Position',
    'PositionDirection',
    'TradingAccount',
    'AccountType',
    'AccountStatus',
    'TradingSignal',
    'SignalType',
    'SignalAction',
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
    'encryption_manager',
    # account
    'AccountManager',
    # 懒加载函数
    'get_data_source',
    'get_executor',
    'get_strategy_manager',
    'get_plugin_manager',
    'get_backtest_engine',
    'get_optimizer',
    'get_ai_predictor',
    'get_sklearn_predictor',
]

# ==================== 懒加载辅助函数 ====================
# 说明：以下函数在首次调用时会自动导入对应的业务模块
# 使用者无需手动 import 业务模块，直接调用这些函数即可


def get_data_source(symbol: str):
    """
    获取数据源实例（懒加载）
    首次调用时自动导入 data 模块
    """
    from src.core.data.data_source_factory import data_source_factory
    return data_source_factory.get_data_source(symbol)


def get_executor(symbol: str):
    """
    获取交易执行器实例（懒加载）
    首次调用时自动导入 execution 模块
    """
    from src.core.execution.executor_factory import executor_factory
    return executor_factory.get_executor(symbol)


def get_strategy_manager():
    """
    获取策略管理器实例（懒加载）
    首次调用时自动导入 strategy 模块
    """
    from src.core.strategy.strategy_manager import StrategyManager
    return StrategyManager()


def get_plugin_manager():
    """
    获取策略插件管理器实例（懒加载）
    首次调用时自动导入 strategy 模块
    """
    from src.core.strategy.plugin_manager import plugin_manager
    return plugin_manager


def get_backtest_engine():
    """
    获取回测引擎实例（懒加载）
    首次调用时自动导入 backtest 模块
    """
    from src.core.backtest.event_driven_engine import EventDrivenEngine
    return EventDrivenEngine()


def get_optimizer():
    """
    获取优化器实例（懒加载）
    首次调用时自动导入 optimizer 和 backtest 模块
    """
    from src.core.optimizer.strategy_optimizer import StrategyOptimizer
    from src.core.backtest.vectorbt_runner import VectorBTRunner
    return StrategyOptimizer(VectorBTRunner())


def get_ai_predictor(model_path: str = None):
    """
    获取 PyTorch LSTM 预测器实例（懒加载）

    注意：需要安装 PyTorch (pip install torch>=2.6.0)
    如果未安装，导入时会自动跳过。

    Args:
        model_path: 模型文件路径

    Returns:
        LSTMPredictor 实例，如果 PyTorch 未安装则返回 None
    """
    try:
        from src.core.ai import LSTMPredictor
        return LSTMPredictor(model_path)
    except ImportError:
        logger.warning("PyTorch 未安装，LSTM 预测器不可用")
        return None


def get_sklearn_predictor(model_path: str = None, classifier_type: str = 'random_forest'):
    """
    获取 scikit-learn 预测器实例（懒加载，默认可用）

    scikit-learn 已在回测与优化部分包含，无需额外安装。

    Args:
        model_path: 模型文件路径
        classifier_type: 分类器类型 ('random_forest', 'gradient_boosting', 'logistic')

    Returns:
        SklearnPredictor 实例
    """
    from src.core.ai import SklearnPredictor
    return SklearnPredictor(model_path, classifier_type=classifier_type)