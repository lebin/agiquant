#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/risk_metrics.py

"""
高级风险指标计算器

功能：
1. VaR（在险价值）- 历史模拟法/参数法
2. CVaR（条件在险价值）
3. 索提诺比率（Sortino Ratio）
4. 卡玛比率（Calmar Ratio）
5. 盈亏分布统计

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 numpy 和 scipy 进行数值计算
- 符合行业标准计算方法
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional


class RiskMetricsCalculator:
    """高级风险指标计算器"""

    @staticmethod
    def calculate_var(returns: pd.Series, confidence: float = 0.95, method: str = 'historical') -> float:
        """
        计算在险价值 (Value at Risk)

        Args:
            returns: 日收益率序列
            confidence: 置信度 (默认 95%)
            method: 'historical' | 'parametric'

        Returns:
            VaR 值（百分比，负值表示亏损）
        """
        if len(returns) < 30:
            return 0.0

        if method == 'historical':
            var = np.percentile(returns, (1 - confidence) * 100)
        else:
            mu = returns.mean()
            sigma = returns.std()
            from scipy.stats import norm
            var = mu + sigma * norm.ppf(1 - confidence)

        return float(var)

    @staticmethod
    def calculate_cvar(returns: pd.Series, confidence: float = 0.95) -> float:
        """
        计算条件在险价值 (Conditional VaR / Expected Shortfall)
        """
        if len(returns) < 30:
            return 0.0

        var = RiskMetricsCalculator.calculate_var(returns, confidence)
        tail_returns = returns[returns <= var]
        if len(tail_returns) == 0:
            return float(var)
        return float(tail_returns.mean())

    @staticmethod
    def calculate_sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.02) -> float:
        """
        计算索提诺比率 (Sortino Ratio)
        只考虑下行风险，比夏普比率更准确
        """
        if len(returns) < 30 or returns.std() == 0:
            return 0.0

        annual_return = returns.mean() * 252
        annual_risk_free = risk_free_rate

        negative_returns = returns[returns < 0]
        if len(negative_returns) == 0:
            return float('inf') if annual_return > annual_risk_free else 0.0

        downside_std = negative_returns.std() * np.sqrt(252)
        if downside_std == 0:
            return 0.0

        return float((annual_return - annual_risk_free) / downside_std)

    @staticmethod
    def calculate_calmar_ratio(returns: pd.Series, max_drawdown: float) -> float:
        """
        计算卡玛比率 (Calmar Ratio)
        年化收益率 / 最大回撤
        """
        if max_drawdown == 0:
            return 0.0
        annual_return = returns.mean() * 252
        return float(annual_return / abs(max_drawdown))

    @staticmethod
    def calculate_win_loss_ratio(trades: pd.DataFrame) -> Dict:
        """计算盈亏分布统计"""
        if trades.empty:
            return {"avg_win": 0, "avg_loss": 0, "win_loss_ratio": 0}

        win_trades = trades[trades['pnl'] > 0]
        loss_trades = trades[trades['pnl'] < 0]

        avg_win = win_trades['pnl'].mean() if not win_trades.empty else 0
        avg_loss = abs(loss_trades['pnl'].mean()) if not loss_trades.empty else 0

        return {
            "avg_win": float(avg_win),
            "avg_loss": float(avg_loss),
            "win_loss_ratio": float(avg_win / avg_loss) if avg_loss > 0 else 0,
            "max_win": float(win_trades['pnl'].max()) if not win_trades.empty else 0,
            "max_loss": float(loss_trades['pnl'].min()) if not loss_trades.empty else 0,
        }