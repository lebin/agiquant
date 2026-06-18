#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/optimizer/strategy_optimizer.py

import numpy as np
import optuna
from typing import Callable, Dict, List, Optional
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.utils.logger import logger


class StrategyOptimizer:
    """策略参数优化器"""

    def __init__(self, backtest_runner: VectorBTRunner):
        self.backtest_runner = backtest_runner
        self.optimization_history = []

    def define_search_space(self, trial: optuna.Trial, param_ranges: Dict) -> Dict:
        """定义参数搜索空间"""
        params = {}
        for param_name, range_val in param_ranges.items():
            if isinstance(range_val, (list, tuple)):
                if len(range_val) == 2:
                    if all(isinstance(x, int) for x in range_val):
                        params[param_name] = trial.suggest_int(param_name, range_val[0], range_val[1])
                    else:
                        params[param_name] = trial.suggest_float(param_name, range_val[0], range_val[1])
                elif len(range_val) == 3:
                    params[param_name] = trial.suggest_float(param_name, range_val[0], range_val[1])
        return params

    def objective(self, trial: optuna.Trial, df, symbol, strategy_func,
                  param_ranges: Dict, target_metric: str = 'sharpe_ratio') -> float:
        """优化目标函数"""
        params = self.define_search_space(trial, param_ranges)
        try:
            result = self.backtest_runner.run_backtest(df, symbol, strategy_func, params)
            metric_value = result.get(target_metric, 0.0)
            self.optimization_history.append({
                'trial': trial.number,
                'params': params,
                'value': metric_value
            })
            return metric_value
        except Exception as e:
            logger.error(f"优化评估失败: {e}")
            return -np.inf

    def optimize(self, df, symbol: str, strategy_func: Callable,
                 param_ranges: Dict, target_metric: str = 'sharpe_ratio',
                 n_trials: int = 50) -> Dict:
        """执行优化"""
        logger.info(f"开始参数优化: {symbol}, 目标: {target_metric}, 试验次数: {n_trials}")

        study = optuna.create_study(direction='maximize')
        study.optimize(lambda trial: self.objective(trial, df, symbol, strategy_func,
                                                   param_ranges, target_metric), n_trials=n_trials)

        self.optimization_history.clear()
        return {
            'best_params': study.best_params,
            'best_value': study.best_value,
            'history': self.optimization_history
        }