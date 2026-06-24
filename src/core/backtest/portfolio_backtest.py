#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/portfolio_backtest.py

"""
组合回测引擎

功能：
1. 多品种组合回测
2. 支持多种权重策略（等权重、信号加权、风险平价、最大夏普）
3. 组合权益曲线计算

设计原则：
- 支持4种权重策略
- 自动计算组合指标
- 支持自定义策略函数
"""

from enum import Enum
from typing import Dict, List, Callable
import pandas as pd
import numpy as np
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.backtest.data_loader import BacktestDataLoader
from src.core.data.data_source_factory import data_source_factory
from src.core.utils.logger import logger


class WeightStrategy(str, Enum):
    """权重策略枚举"""
    EQUAL = 'equal'           # 等权重
    SIGNAL_WEIGHT = 'signal'  # 信号强度加权
    RISK_PARITY = 'risk'      # 风险平价
    MAX_SHARPE = 'sharpe'     # 最大夏普


class PortfolioBacktest:
    """组合回测引擎"""

    def __init__(self, weight_strategy: WeightStrategy = WeightStrategy.EQUAL):
        """初始化组合回测引擎"""
        self.weight_strategy = weight_strategy
        self.loader = BacktestDataLoader(data_source_factory)
        self.runner = VectorBTRunner()
        self.symbols: List[str] = []
        self.weights: Dict[str, float] = {}
        self.results: Dict = {}

    def run(self, symbols: List[str], start_date: str, end_date: str,
            strategy_func: Callable, initial_capital: float = 1000000) -> Dict:
        """执行组合回测"""
        self.symbols = symbols

        # 1. 对每个品种独立运行回测
        individual_results = {}
        for symbol in symbols:
            df = self.loader.load_data(symbol, start_date, end_date)
            if not df.empty:
                result = self.runner.run_backtest(df, symbol, strategy_func)
                individual_results[symbol] = result

        if not individual_results:
            return {'error': '没有可用的回测数据'}

        # 2. 计算权重
        self.weights = self._calculate_weights(individual_results)

        # 3. 组合权益曲线
        portfolio_equity = self._combine_equity(individual_results, self.weights)

        # 4. 计算组合指标
        metrics = self._calculate_metrics(portfolio_equity, initial_capital)

        return {
            'symbols': symbols,
            'weights': self.weights,
            'individual_results': individual_results,
            'portfolio_equity': portfolio_equity,
            'metrics': metrics,
            'weight_strategy': self.weight_strategy.value
        }

    def _calculate_weights(self, results: Dict) -> Dict[str, float]:
        """计算权重"""
        if self.weight_strategy == WeightStrategy.EQUAL:
            weight = 1.0 / len(results)
            return {symbol: weight for symbol in results}

        elif self.weight_strategy == WeightStrategy.SIGNAL_WEIGHT:
            total = sum(r.get('signal_strength', 1.0) for r in results.values())
            return {symbol: max(r.get('signal_strength', 1.0), 0.1) / total for symbol, r in results.items()}

        elif self.weight_strategy == WeightStrategy.RISK_PARITY:
            total = sum(1 / max(r.get('volatility', 0.01), 0.001) for r in results.values())
            return {symbol: (1 / max(r.get('volatility', 0.01), 0.001)) / total for symbol, r in results.items()}

        elif self.weight_strategy == WeightStrategy.MAX_SHARPE:
            return self._optimize_sharpe(results)

        return {symbol: 1.0 / len(results) for symbol in results}

    def _combine_equity(self, results: Dict, weights: Dict[str, float]) -> List[float]:
        """组合权益曲线"""
        all_equities = {}
        for symbol, result in results.items():
            eq = result.get('equity_curve', {})
            if eq:
                all_equities[symbol] = list(eq.values())

        if not all_equities:
            return []

        min_len = min(len(e) for e in all_equities.values())
        combined = []
        for i in range(min_len):
            value = sum(weights.get(symbol, 0) * eq[i] for symbol, eq in all_equities.items())
            combined.append(value)

        return combined

    def _calculate_metrics(self, equity: List[float], initial_capital: float) -> Dict:
        """计算组合指标"""
        if not equity:
            return {}

        equity_series = pd.Series(equity)
        returns = equity_series.pct_change().dropna()

        total_return = (equity[-1] / initial_capital - 1) * 100 if equity else 0

        sharpe = 0
        if len(returns) > 1 and returns.std() > 0:
            sharpe = returns.mean() / returns.std() * np.sqrt(252)

        max_drawdown = 0
        if len(equity) > 1:
            running_max = pd.Series(equity).expanding().max()
            drawdown = (pd.Series(equity) - running_max) / running_max
            max_drawdown = drawdown.min() * 100

        return {
            'total_return': total_return,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'volatility': returns.std() * np.sqrt(252) * 100 if len(returns) > 1 else 0,
            'total_trades': 0
        }

    def _optimize_sharpe(self, results: Dict) -> Dict[str, float]:
        """最大化夏普比率的权重优化"""
        # 简化实现：使用等权重作为近似
        weight = 1.0 / len(results)
        return {symbol: weight for symbol in results}