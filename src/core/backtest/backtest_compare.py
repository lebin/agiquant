#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
回测对比功能
"""

import pandas as pd
from typing import Dict, List
from core.backtest.vectorbt_runner import VectorBTRunner
from core.utils.logger import logger

class BacktestCompare:
    """回测对比器"""
    
    def __init__(self):
        self.runner = VectorBTRunner()
        
    def compare(self, df: pd.DataFrame, symbol: str,
                param_groups: List[Dict], strategy_func) -> Dict:
        """
        对比多组参数的回测结果
        param_groups: [{'id': 'group1', 'params': {...}}, {...}]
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