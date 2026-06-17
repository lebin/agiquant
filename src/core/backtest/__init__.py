#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/backtest/__init__.py
"""
回测模块
"""

from .vectorbt_runner import VectorBTRunner
from .slippage_model import DynamicSlippageModel
from .backtest_compare import BacktestCompare
from .data_loader import BacktestDataLoader

__all__ = [
    'VectorBTRunner',
    'DynamicSlippageModel',
    'BacktestCompare',
    'BacktestDataLoader',
]