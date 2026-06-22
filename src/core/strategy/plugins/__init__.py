#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/__init__.py

"""
策略插件模块 - 包含所有基于江恩理论实现的量化策略
"""

from .trend_follow import TrendFollowStrategy
from .trend_reversal import TrendReversalStrategy
from .double_bottom import DoubleBottomStrategy
from .breakout import BreakoutStrategy
from .rdp_top import RDPTopStrategy
from .rdp_bottom import RDPBottomStrategy
from .exhaustion_gap import ExhaustionGapStrategy
from .fifty_percent import FiftyPercentRetracementStrategy
from .volume_confirmation import VolumeConfirmationStrategy

STRATEGY_REGISTRY = {
    'S01': TrendFollowStrategy,
    'S02': TrendReversalStrategy,
    'S03': DoubleBottomStrategy,
    'S04': BreakoutStrategy,
    'S05': RDPTopStrategy,
    'S06': RDPBottomStrategy,
    'S07': ExhaustionGapStrategy,
    'S08': FiftyPercentRetracementStrategy,
    'S09': VolumeConfirmationStrategy,
}

__all__ = [
    'TrendFollowStrategy',
    'TrendReversalStrategy',
    'DoubleBottomStrategy',
    'BreakoutStrategy',
    'RDPTopStrategy',
    'RDPBottomStrategy',
    'ExhaustionGapStrategy',
    'FiftyPercentRetracementStrategy',
    'VolumeConfirmationStrategy',
    'STRATEGY_REGISTRY',
]