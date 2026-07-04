#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
自动参数优化器

白皮书第四章4.2节：
- 使用遗传算法、网格寻优对参数进行离线优化
- 目标：最大化卡玛比率（总收益/最大回撤）
- 约束：最大回撤<20%，平均盈亏比>1.5
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import random

from src.core.utils.logger import logger


@dataclass
class OptimizationResult:
    """优化结果"""
    best_params: Dict[str, float]
    best_score: float
    iterations: int
    history: List[Dict] = field(default_factory=list)


class AutoParameterOptimizer:
    """自动参数优化器"""

    def __init__(self):
        self._param_ranges: Dict[str, Tuple[float, float]] = {}
        self._history: List[Dict] = []

    def define_search_space(self, param_name: str,
                           min_val: float, max_val: float) -> None:
        """定义参数搜索范围"""
        self._param_ranges[param_name] = (min_val, max_val)

    def optimize(self, objective_func, n_trials: int = 50,
                param_ranges: Dict[str, Tuple[float, float]] = None) -> OptimizationResult:
        """执行参数优化（网格搜索+随机搜索混合）"""
        if param_ranges:
            self._param_ranges = param_ranges

        best_score = float('-inf')
        best_params = {}
        history = []

        for i in range(n_trials):
            # 生成随机参数组合
            params = {}
            for name, (min_val, max_val) in self._param_ranges.items():
                params[name] = random.uniform(min_val, max_val)

            # 评估
            try:
                score = objective_func(params)
            except Exception as e:
                logger.warning(f"优化迭代{i}失败: {e}")
                continue

            history.append({'params': params.copy(), 'score': score})

            if score > best_score:
                best_score = score
                best_params = params.copy()

        return OptimizationResult(
            best_params=best_params,
            best_score=best_score,
            iterations=n_trials,
            history=history,
        )

    def grid_search(self, objective_func,
                   param_grid: Dict[str, List[float]] = None) -> OptimizationResult:
        """网格搜索"""
        if param_grid:
            self._param_ranges = {k: (min(v), max(v)) for k, v in param_grid.items()}

        best_score = float('-inf')
        best_params = {}
        history = []

        # 生成所有组合
        import itertools
        keys = list(self._param_ranges.keys())
        values = [list(range(int(self._param_ranges[k][0]*10),
                             int(self._param_ranges[k][1]*10)+1))
                  for k in keys]

        for combo in itertools.product(*values):
            params = {keys[i]: combo[i] / 10.0 for i in range(len(keys))}
            try:
                score = objective_func(params)
            except Exception:
                continue
            history.append({'params': params.copy(), 'score': score})
            if score > best_score:
                best_score = score
                best_params = params.copy()

        return OptimizationResult(
            best_params=best_params,
            best_score=best_score,
            iterations=len(history),
            history=history,
        )
