#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
江恩策略基类

白皮书V9.5第五章所有策略的公共基类。
提供江恩点计算、形态识别、止损设置等公共方法。
"""

from abc import abstractmethod
from typing import Optional, List, Dict, Tuple
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class GannStrategyBase(BaseStrategy):
    """江恩策略基类"""

    # 默认参数（可被子类覆盖或AI优化）
    DEFAULT_PARAMS = {
        'stop_loss_gann_points': 3,      # 止损距离（江恩点数）
        'pyramid_distance_points': 5,    # 金字塔加仓间距（江恩点数）
        'volume_confirm_period': 20,     # 成交量确认周期
        'breakout_confirm_days': 3,      # 突破确认天数
        'reversal_confirm_bars': 2,      # 反转确认K线数
    }

    def __init__(self, config: dict = None):
        super().__init__(config)
        self._bars: List[Bar] = []
        self._history_highs: List[float] = []
        self._history_lows: List[float] = []

        # V9.5 风控引擎
        from src.core.risk.tick_size_manager import TickSizeManager
        from src.core.risk.gann_point_calculator import GannPointCalculator
        self.tick_manager = TickSizeManager()
        self.gann_calculator = GannPointCalculator()

    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理"""
        self._bars.append(bar)
        self._update_history(bar)

        if len(self._bars) < 50:
            return None

        return self.detect_signal(bar)

    @abstractmethod
    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        """检测信号（子类实现）"""
        pass

    def _update_history(self, bar: Bar):
        """更新历史高低点"""
        self._history_highs.append(bar.high)
        self._history_lows.append(bar.low)
        if len(self._history_highs) > 200:
            self._history_highs.pop(0)
            self._history_lows.pop(0)

    def calculate_gann_points(self, n_value: float, price_per_point: float) -> float:
        """计算江恩点对应的价格距离"""
        return self.gann_calculator.gann_points_to_price(1, price_per_point)

    def calculate_stop_loss(self, entry_price: float, direction: str,
                           gann_points: int = 3) -> float:
        """计算止损价"""
        tick = self.tick_manager.get_tick_size(self._bars[-1].symbol if self._bars else "")
        price_per_point = tick * 10
        stop_distance = self.gann_calculator.gann_points_to_price(gann_points, price_per_point)

        if direction == 'long':
            return entry_price - stop_distance
        else:
            return entry_price + stop_distance

    def find_support_resistance(self, lookback: int = 50) -> Tuple[List[float], List[float]]:
        """查找支撑位和阻力位"""
        if len(self._bars) < lookback:
            return [], []

        highs = [b.high for b in self._bars[-lookback:]]
        lows = [b.low for b in self._bars[-lookback:]]

        # 简化：使用滚动最高/最低
        resistance = max(highs)
        support = min(lows)

        return [support], [resistance]

    def detect_double_bottom(self, lookback: int = 20) -> bool:
        """检测双底形态"""
        if len(self._bars) < lookback:
            return False

        lows = [b.low for b in self._bars[-lookback:]]
        min_idx = lows.index(min(lows))

        # 检查是否在近期形成双底
        if min_idx < 5 or min_idx > lookback - 5:
            return False

        first_low = min(lows[:min_idx])
        second_low = min(lows[min_idx:])

        # 两个低点相近（误差<2%）
        if abs(first_low - second_low) / first_low < 0.02:
            # 当前价格高于双底
            if self._bars[-1].close > max(first_low, second_low):
                return True

        return False

    def detect_triple_bottom(self, lookback: int = 30) -> bool:
        """检测三重底形态"""
        if len(self._bars) < lookback:
            return False

        lows = [b.low for b in self._bars[-lookback:]]
        # 找3个局部最低点
        min1_idx = lows.index(min(lows[:10]))
        min2_idx = min_idx = 10 + lows[10:].index(min(lows[10:20]))
        min3_idx = 20 + lows[20:].index(min(lows[20:]))

        if min1_idx >= min2_idx or min2_idx >= min3_idx:
            return False

        # 三个低点相近
        lows_vals = [lows[min1_idx], lows[min2_idx], lows[min3_idx]]
        avg = sum(lows_vals) / 3
        if all(abs(l - avg) / avg < 0.02 for l in lows_vals):
            if self._bars[-1].close > avg:
                return True

        return False

    def detect_consolidation(self, weeks: int = 6) -> bool:
        """检测横盘整理（规则6：脱缰野马前置条件）"""
        lookback = weeks * 5  # 近似交易日
        if len(self._bars) < lookback:
            return False

        highs = [b.high for b in self._bars[-lookback:]]
        lows = [b.low for b in self._bars[-lookback:]]

        range_pct = (max(highs) - min(lows)) / min(lows)
        return range_pct < 0.10  # 波幅<10%

    def detect_volume_confirmation(self, bar: Bar, period: int = 20) -> bool:
        """成交量确认"""
        if len(self._bars) < period + 1:
            return False

        avg_vol = sum(b.volume for b in self._bars[-period-1:-1]) / period
        return bar.volume > avg_vol * 1.5  # 放量1.5倍
