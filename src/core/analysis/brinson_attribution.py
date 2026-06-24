#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/brinson_attribution.py

"""
Brinson 绩效归因模型

将超额收益分解为三个部分：
1. 资产配置效应 (Allocation Effect)
2. 择股效应 (Selection Effect)
3. 交互效应 (Interaction Effect)

设计原则：
- 符合 Brinson 归因行业标准
- 支持多资产类别
- 返回结构化数据
"""

from typing import Dict, List
import pandas as pd


class BrinsonAttribution:
    """Brinson 绩效归因模型"""

    def __init__(self, benchmark_weights: Dict[str, float], benchmark_returns: Dict[str, float]):
        """
        初始化 Brinson 归因

        Args:
            benchmark_weights: 基准组合权重 {'asset1': 0.4, 'asset2': 0.6}
            benchmark_returns: 各基准资产的收益率 {'asset1': 0.05, 'asset2': 0.03}
        """
        self.benchmark_weights = benchmark_weights
        self.benchmark_returns = benchmark_returns

    def analyze(self, portfolio_weights: Dict[str, float], portfolio_returns: Dict[str, float]) -> Dict:
        """
        执行 Brinson 归因分析

        Args:
            portfolio_weights: 组合权重
            portfolio_returns: 组合各资产收益率

        Returns:
            {
                total_excess: 总超额收益,
                allocation_effect: 资产配置效应,
                selection_effect: 择股效应,
                interaction_effect: 交互效应,
                allocation_pct: 配置效应占比,
                selection_pct: 择股效应占比,
                interaction_pct: 交互效应占比
            }
        """
        all_assets = set(portfolio_weights.keys()) | set(self.benchmark_weights.keys())

        allocation_effect = 0
        selection_effect = 0
        interaction_effect = 0

        for asset in all_assets:
            w_p = portfolio_weights.get(asset, 0)
            w_b = self.benchmark_weights.get(asset, 0)
            r_p = portfolio_returns.get(asset, 0)
            r_b = self.benchmark_returns.get(asset, 0)

            allocation_effect += (w_p - w_b) * r_b
            selection_effect += w_b * (r_p - r_b)
            interaction_effect += (w_p - w_b) * (r_p - r_b)

        portfolio_total = sum(portfolio_weights.get(a, 0) * portfolio_returns.get(a, 0) for a in all_assets)
        benchmark_total = sum(self.benchmark_weights.get(a, 0) * self.benchmark_returns.get(a, 0) for a in all_assets)
        total_excess = portfolio_total - benchmark_total

        if total_excess != 0:
            allocation_pct = allocation_effect / total_excess * 100
            selection_pct = selection_effect / total_excess * 100
            interaction_pct = interaction_effect / total_excess * 100
        else:
            allocation_pct = selection_pct = interaction_pct = 0

        return {
            "total_excess": float(total_excess),
            "allocation_effect": float(allocation_effect),
            "selection_effect": float(selection_effect),
            "interaction_effect": float(interaction_effect),
            "allocation_pct": float(allocation_pct),
            "selection_pct": float(selection_pct),
            "interaction_pct": float(interaction_pct)
        }