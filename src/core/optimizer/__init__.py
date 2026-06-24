#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/optimizer/__init__.py

"""
参数优化模块 - 按需导出

功能：
1. 策略参数自动优化（基于 Optuna）
2. 多目标优化支持
3. 组合优化（最大夏普/最小波动）

依赖：
    optuna>=3.6.0

设计原则：
- 使用 Optuna 进行贝叶斯优化
- 支持自定义目标函数
- 优化历史记录
"""

from .strategy_optimizer import StrategyOptimizer
from .portfolio_optimizer import PortfolioOptimizer

__all__ = ['StrategyOptimizer', 'PortfolioOptimizer']