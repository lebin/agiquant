#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/monthly_heatmap.py

"""
月度收益热力图数据生成器

功能：
1. 按月份聚合日收益率
2. 生成月度收益矩阵（用于前端热力图）
3. 返回结构化数据供 ECharts 渲染

设计原则：
- 输入日收益率序列
- 输出月度收益矩阵
- 支持多年度数据
"""

import pandas as pd
from typing import Dict


class MonthlyHeatmapGenerator:
    """月度收益热力图数据生成器"""

    @staticmethod
    def generate(daily_returns: pd.Series) -> Dict:
        """
        生成月度收益矩阵（用于前端热力图）

        Returns:
            {
                "years": [2025, 2026],
                "months": ["Jan", "Feb", ...],
                "data": [[0.02, -0.01, ...], [...]]
            }
        """
        if daily_returns.empty:
            return {"years": [], "months": [], "data": []}

        monthly_returns = daily_returns.groupby([
            daily_returns.index.year,
            daily_returns.index.month
        ]).apply(lambda x: (1 + x).prod() - 1)

        years = sorted(set(monthly_returns.index.get_level_values(0)))
        months = list(range(1, 13))

        matrix = []
        for year in years:
            row = []
            for month in months:
                try:
                    value = monthly_returns.loc[(year, month)]
                    row.append(round(float(value) * 100, 2))
                except KeyError:
                    row.append(None)
            matrix.append(row)

        return {
            "years": years,
            "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                       "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
            "data": matrix
        }