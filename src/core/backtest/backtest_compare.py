#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/backtest_compare.py

"""
回测对比器

功能：
1. 对比多组参数的回测结果
2. 生成对比报告
3. 可视化权益曲线

设计原则：
- 支持多组参数同时回测
- 自动汇总对比指标
"""

import pandas as pd
from typing import Dict, List, Callable
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.utils.logger import logger


class BacktestCompare:
    """回测对比器"""

    def __init__(self):
        """初始化回测对比器"""
        self.runner = VectorBTRunner()

    def compare(self, df: pd.DataFrame, symbol: str,
                param_groups: List[Dict], strategy_func: Callable) -> Dict:
        """
        对比多组参数的回测结果

        Args:
            df: K线数据
            symbol: 品种代码
            param_groups: 参数组列表 [{'id': 'group1', 'params': {...}}, ...]
            strategy_func: 策略函数

        Returns:
            对比结果字典
        """
        results = []
        equity_curves = {}

        for group in param_groups:
            logger.info(f"回测参数组: {group['id']}")
            result = self.runner.run_backtest(
                df, symbol, strategy_func, group.get('params')
            )
            results.append({
                'id': group['id'],
                'total_return': result.get('total_return', 0),
                'sharpe_ratio': result.get('sharpe_ratio', 0),
                'max_drawdown': result.get('max_drawdown', 0),
                'win_rate': result.get('win_rate', 0)
            })
            equity_curves[group['id']] = result.get('equity_curve', {})

        return {
            'comparison': results,
            'equity_curves': equity_curves
        }