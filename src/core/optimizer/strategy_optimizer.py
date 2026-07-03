#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/optimizer/strategy_optimizer.py

"""
策略参数优化器（基于 Optuna）

功能：
1. 自动搜索最优策略参数
2. 支持多种目标函数（夏普比率、总收益率等）
3. 优化历史记录

依赖：
    optuna>=3.6.0

设计原则：
- 使用 Optuna 的贝叶斯优化
- 支持自定义参数空间
- 优化过程可中断/恢复
"""

import numpy as np
import optuna
from typing import Callable, Dict, List, Optional
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.utils.logger import logger


class StrategyOptimizer:
    """策略参数优化器"""

    def __init__(self, backtest_runner: VectorBTRunner):
        """
        初始化策略优化器

        Args:
            backtest_runner: 回测执行器
        """
        self.backtest_runner = backtest_runner
        self.optimization_history = []

    def define_search_space(self, trial: optuna.Trial, param_ranges: Dict) -> Dict:
        """
        定义参数搜索空间

        Args:
            trial: Optuna 试验对象
            param_ranges: 参数范围字典

        Returns:
            参数字典
        """
        params = {}

        for param_name, range_val in param_ranges.items():
            if isinstance(range_val, (list, tuple)):
                if len(range_val) == 2:
                    # 整数范围
                    if all(isinstance(x, int) for x in range_val):
                        params[param_name] = trial.suggest_int(param_name, range_val[0], range_val[1])
                    else:
                        params[param_name] = trial.suggest_float(param_name, range_val[0], range_val[1])
                elif len(range_val) == 3:
                    # 带步长的浮点数范围
                    params[param_name] = trial.suggest_float(param_name, range_val[0], range_val[1])

        return params

    def objective(self, trial: optuna.Trial, df, symbol, strategy_func,
                  param_ranges: Dict, target_metric: str = 'sharpe_ratio') -> float:
        """
        优化目标函数

        Args:
            trial: Optuna 试验对象
            df: K线数据
            symbol: 品种代码
            strategy_func: 策略函数
            param_ranges: 参数范围
            target_metric: 目标指标

        Returns:
            指标值（越大越好）
        """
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
        """
        执行优化

        Args:
            df: K线数据
            symbol: 品种代码
            strategy_func: 策略函数
            param_ranges: 参数范围
            target_metric: 目标指标
            n_trials: 试验次数

        Returns:
            优化结果字典
        """
        logger.info(f"开始参数优化: {symbol}, 目标: {target_metric}, 试验次数: {n_trials}")

        study = optuna.create_study(direction='maximize')

        study.optimize(
            lambda trial: self.objective(trial, df, symbol, strategy_func,
                                        param_ranges, target_metric),
            n_trials=n_trials
        )

        # 清空历史（已保存在 study 中）
        self.optimization_history.clear()

        def _safe_float(v):
            """将 numpy inf/nan 转为 None，兼容 JSON 序列化"""
            if v is None:
                return None
            try:
                fv = float(v)
                if np.isnan(fv) or np.isinf(fv):
                    return None
                return fv
            except (ValueError, TypeError):
                return None

        return {
            'best_params': study.best_params,
            'best_value': _safe_float(study.best_value),
            'history': [
                {'trial': t.number, 'params': t.params, 'value': _safe_float(t.value)}
                for t in study.trials if t.value is not None
            ]
        }