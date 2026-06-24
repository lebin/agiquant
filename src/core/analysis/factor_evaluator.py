#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/factor_evaluator.py

"""
因子评估器

功能：
1. IC（信息系数）计算
2. IR（信息比率）计算
3. 分组收益分析
4. 单调性检查

设计原则：
- 使用 pandas 进行因子分析
- 符合行业标准 IC/IR 计算方法
- 支持分组收益可视化
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional


class FactorEvaluator:
    """因子评估器"""

    @staticmethod
    def calculate_ic(factor_values: pd.Series, forward_returns: pd.Series,
                     method: str = 'rank') -> float:
        """
        计算信息系数 (IC)

        Args:
            factor_values: 因子值序列
            forward_returns: 未来收益率序列
            method: 'rank' (Spearman) 或 'pearson'

        Returns:
            IC 值
        """
        valid_idx = factor_values.notna() & forward_returns.notna()
        f_vals = factor_values[valid_idx]
        f_ret = forward_returns[valid_idx]

        if len(f_vals) < 10:
            return 0.0

        if method == 'rank':
            return float(f_vals.corr(f_ret, method='spearman'))
        else:
            return float(f_vals.corr(f_ret, method='pearson'))

    @staticmethod
    def evaluate_factor(df: pd.DataFrame, factor_name: str,
                        factor_values: pd.Series,
                        period: int = 5) -> Dict:
        """
        综合评估因子

        Args:
            df: K线数据
            factor_name: 因子名称
            factor_values: 因子值序列
            period: 预测窗口

        Returns:
            {
                factor_name: 因子名称,
                ic_rank: 秩相关系数IC,
                ic_pearson: 皮尔逊相关系数IC,
                group_returns: 分组收益,
                is_monotonic: 是否单调,
                signal_count: 有效信号数量
            }
        """
        # 计算未来 N 期收益率
        future_returns = df['close'].shift(-period) / df['close'] - 1

        valid_idx = factor_values.notna() & future_returns.notna()
        f_vals = factor_values[valid_idx]
        f_ret = future_returns[valid_idx]

        if len(f_vals) < 10:
            return {
                'factor_name': factor_name,
                'ic_rank': 0.0,
                'ic_pearson': 0.0,
                'group_returns': {},
                'is_monotonic': False,
                'signal_count': len(f_vals)
            }

        ic_rank = FactorEvaluator.calculate_ic(f_vals, f_ret, 'rank')
        ic_pearson = FactorEvaluator.calculate_ic(f_vals, f_ret, 'pearson')

        # 分组收益
        try:
            quantiles = pd.qcut(f_vals, 5, labels=False, duplicates='drop')
            group_returns = f_ret.groupby(quantiles).mean()
            is_monotonic = (group_returns.sort_index().is_monotonic_increasing or
                            group_returns.sort_index().is_monotonic_decreasing)
        except:
            group_returns = pd.Series()
            is_monotonic = False

        return {
            'factor_name': factor_name,
            'ic_rank': round(ic_rank, 4),
            'ic_pearson': round(ic_pearson, 4),
            'group_returns': group_returns.to_dict(),
            'is_monotonic': is_monotonic,
            'signal_count': len(f_vals)
        }