#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
市场自适应模块

根据市场状态动态调整策略参数：
- 趋势市场：放宽止损，加大仓位
- 震荡市场：收紧止损，减小仓位
- 高波动市场：使用N值缩减后的5%
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional

from src.core.utils.logger import logger


class MarketRegime(str, Enum):
    """市场状态"""
    TRENDING_UP = "trending_up"      # 上升趋势
    TRENDING_DOWN = "trending_down"  # 下降趋势
    RANGING = "ranging"              # 震荡
    HIGH_VOLATILITY = "high_vol"     # 高波动


@dataclass
class AdaptedParams:
    """自适应参数"""
    stop_loss_gann_points: int = 3
    pyramid_distance_points: int = 5
    position_size_factor: float = 1.0
    n_value_ratio: float = 0.10
    regime: MarketRegime = MarketRegime.RANGING


class MarketAdaptation:
    """市场自适应模块"""

    def __init__(self):
        self._current_regime = MarketRegime.RANGING
        self._regime_history: List[MarketRegime] = []

    def detect_regime(self, closes: list, highs: list = None,
                     lows: list = None, volume: list = None) -> MarketRegime:
        """检测市场状态"""
        if len(closes) < 20:
            return MarketRegime.RANGING

        # 计算近期趋势
        recent = closes[-20:]
        ma20 = sum(recent) / len(recent)
        ma10 = sum(recent[-10:]) / 10

        # 判断趋势
        if ma10 > ma20 * 1.02:
            regime = MarketRegime.TRENDING_UP
        elif ma10 < ma20 * 0.98:
            regime = MarketRegime.TRENDING_DOWN
        else:
            regime = MarketRegime.RANGING

        # 检查高波动
        if len(closes) >= 20:
            returns = [(closes[i] - closes[i-1]) / closes[i-1]
                      for i in range(1, len(closes[-20:]))]
            volatility = (sum(r**2 for r in returns) / len(returns)) ** 0.5
            if volatility > 0.03:
                regime = MarketRegime.HIGH_VOLATILITY

        self._current_regime = regime
        self._regime_history.append(regime)
        return regime

    def get_adapted_params(self, regime: MarketRegime = None) -> AdaptedParams:
        """根据市场状态返回自适应参数"""
        if regime is None:
            regime = self._current_regime

        if regime == MarketRegime.TRENDING_UP:
            return AdaptedParams(
                stop_loss_gann_points=5,  # 放宽止损
                pyramid_distance_points=5,
                position_size_factor=1.2,  # 加大仓位
                n_value_ratio=0.12,
                regime=regime,
            )
        elif regime == MarketRegime.TRENDING_DOWN:
            return AdaptedParams(
                stop_loss_gann_points=3,
                pyramid_distance_points=5,
                position_size_factor=0.8,  # 减小仓位
                n_value_ratio=0.10,
                regime=regime,
            )
        elif regime == MarketRegime.HIGH_VOLATILITY:
            return AdaptedParams(
                stop_loss_gann_points=2,  # 收紧止损
                pyramid_distance_points=5,
                position_size_factor=0.5,  # 大幅减仓
                n_value_ratio=0.05,  # 使用缩减后的N值
                regime=regime,
            )
        else:  # RANGING
            return AdaptedParams(
                stop_loss_gann_points=3,
                pyramid_distance_points=5,
                position_size_factor=1.0,
                n_value_ratio=0.10,
                regime=regime,
            )

    @property
    def current_regime(self) -> MarketRegime:
        return self._current_regime
