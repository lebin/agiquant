#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/optimizer/portfolio_optimizer.py

"""
组合优化器 - 寻找最优权重分配

功能：
1. 最大夏普比率优化
2. 最小波动率优化
3. 最大收益优化

设计原则：
- 使用 scipy.optimize 进行数值优化
- 支持约束条件（权重和为1，权重 >= 0）
- 返回最优权重
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional


class PortfolioOptimizer:
    """组合优化器"""

    def optimize(self, returns: pd.DataFrame, method: str = 'max_sharpe') -> Dict:
        """
        优化组合权重

        Args:
            returns: 各品种收益率矩阵
            method: 'max_sharpe' | 'min_volatility' | 'max_return'

        Returns:
            最优权重字典
        """
        if returns.empty or len(returns.columns) < 2:
            return {}

        if method == 'max_sharpe':
            return self._optimize_sharpe(returns)
        elif method == 'min_volatility':
            return self._optimize_volatility(returns)
        elif method == 'max_return':
            return self._optimize_return(returns)
        return {}

    def _optimize_sharpe(self, returns: pd.DataFrame) -> Dict:
        """最大化夏普比率"""
        try:
            from scipy.optimize import minimize

            n = len(returns.columns)
            mean_returns = returns.mean()
            cov_matrix = returns.cov()

            def objective(weights):
                port_return = np.sum(mean_returns * weights) * 252
                port_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix * 252, weights)))
                return -port_return / port_vol if port_vol > 0 else -np.inf

            constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
            bounds = tuple((0, 1) for _ in range(n))

            result = minimize(objective, n * [1/n], method='SLSQP',
                            bounds=bounds, constraints=constraints)

            if result.success:
                return dict(zip(returns.columns, result.x))
            return {col: 1.0 / n for col in returns.columns}

        except ImportError:
            return {col: 1.0 / len(returns.columns) for col in returns.columns}

    def _optimize_volatility(self, returns: pd.DataFrame) -> Dict:
        """最小化波动率"""
        try:
            from scipy.optimize import minimize

            n = len(returns.columns)
            cov_matrix = returns.cov()

            def objective(weights):
                return np.sqrt(np.dot(weights.T, np.dot(cov_matrix * 252, weights)))

            constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
            bounds = tuple((0, 1) for _ in range(n))

            result = minimize(objective, n * [1/n], method='SLSQP',
                            bounds=bounds, constraints=constraints)

            if result.success:
                return dict(zip(returns.columns, result.x))
            return {col: 1.0 / n for col in returns.columns}

        except ImportError:
            return {col: 1.0 / len(returns.columns) for col in returns.columns}

    def _optimize_return(self, returns: pd.DataFrame) -> Dict:
        """最大化收益"""
        try:
            from scipy.optimize import minimize

            n = len(returns.columns)
            mean_returns = returns.mean()

            def objective(weights):
                return -np.sum(mean_returns * weights) * 252

            constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
            bounds = tuple((0, 1) for _ in range(n))

            result = minimize(objective, n * [1/n], method='SLSQP',
                            bounds=bounds, constraints=constraints)

            if result.success:
                return dict(zip(returns.columns, result.x))
            return {col: 1.0 / n for col in returns.columns}

        except ImportError:
            return {col: 1.0 / len(returns.columns) for col in returns.columns}