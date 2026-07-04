#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
江恩做多9规则策略

白皮书V9.5第五章原则3：
规则1: 老底/老顶支撑区买入
规则2: 趋势确认的稳健买入
规则3: 最安全的突破后回调买入
规则4: 时间周期确认买入
规则5: 时间周期确认买入（同规则4）
规则6: 突破点追击（脱缰野马）
规则7: 50%回撤位与关键分数位买入
规则8: 双底/三重底买入
规则9: 极端末期的2天回调买入
+ 3.9: 衰竭缺口与反转信号日买入
"""

from typing import Optional, List
from src.strategies.gann_base import GannStrategyBase
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class GannLongRule1Support(GannStrategyBase):
    """规则1：老底/老顶支撑区买入"""
    STRATEGY_ID = "s_v95_long_rule1_support"
    STRATEGY_NAME = "江恩做多-老底支撑买入"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 100:
            return None

        support, resistance = self.find_support_resistance(100)
        if not support:
            return None

        # 检查价格是否接近支撑位（误差<2%）
        for s in support:
            if abs(bar.close - s) / s < 0.02:
                # 检查是否第4次触及（禁止买入）
                touches = sum(1 for b in self._bars[-50:]
                             if abs(b.low - s) / s < 0.02)
                if touches >= 4:
                    return None

                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.RDP_BOTTOM,
                    action=SignalAction.BUY,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(bar.close, 'long', 3),
                    confidence=0.8,
                    strategy_id=self.STRATEGY_ID,
                )
        return None


class GannLongRule2TrendConfirm(GannStrategyBase):
    """规则2：趋势确认的稳健买入"""
    STRATEGY_ID = "s_v95_long_rule2_trend"
    STRATEGY_NAME = "江恩做多-趋势确认买入"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 50:
            return None

        # 检查是否穿越前几个星期的一系列顶部
        recent_highs = [b.high for b in self._bars[-20:]]
        prev_highs = [b.high for b in self._bars[-50:-20]]

        if not prev_highs:
            return None

        resistance = max(prev_highs)
        if bar.close > resistance and bar.close > bar.open:
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.BREAKOUT,
                action=SignalAction.BUY,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(bar.close, 'long', 3),
                confidence=0.85,
                strategy_id=self.STRATEGY_ID,
            )
        return None


class GannLongRule3SafestEntry(GannStrategyBase):
    """规则3：最安全的突破后回调买入"""
    STRATEGY_ID = "s_v95_long_rule3_safest"
    STRATEGY_NAME = "江恩做多-突破回调买入"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 50:
            return None

        # 检查是否突破前顶
        prev_highs = [b.high for b in self._bars[-50:-5]]
        resistance = max(prev_highs)

        if bar.close <= resistance:
            return None

        # 检查是否回调到前顶附近
        if abs(bar.close - resistance) / resistance < 0.02:
            # 检查回调最低点
            recent_lows = [b.low for b in self._bars[-5:]]
            pullback_low = min(recent_lows)

            if pullback_low > resistance * 0.98:  # 回调不破前顶
                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.RETRACEMENT,
                    action=SignalAction.BUY,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(pullback_low, 'long', 2),
                    confidence=0.9,
                    strategy_id=self.STRATEGY_ID,
                )
        return None


class GannLongRule6Breakout(GannStrategyBase):
    """规则6：突破点追击（脱缰野马）"""
    STRATEGY_ID = "s_v95_long_rule6_breakout"
    STRATEGY_NAME = "江恩做多-突破追击"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 50:
            return None

        # 检查是否横盘6-10周
        if not self.detect_consolidation(8):
            return None

        # 检查是否突破区间顶端
        highs = [b.high for b in self._bars[-50:]]
        resistance = max(highs)

        if bar.close > resistance:
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.BREAKOUT,
                action=SignalAction.BUY,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(resistance, 'long', 2),
                confidence=0.95,
                strategy_id=self.STRATEGY_ID,
            )
        return None


class GannLongRule7FiftyPercent(GannStrategyBase):
    """规则7：50%回撤位买入"""
    STRATEGY_ID = "s_v95_long_rule7_fifty"
    STRATEGY_NAME = "江恩做多-50%回撤买入"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 50:
            return None

        # 计算前轮高低点
        highs = [b.high for b in self._bars[-50:]]
        lows = [b.low for b in self._bars[-50:]]
        swing_high = max(highs)
        swing_low = min(lows)

        # 50%回撤位
        fifty_pct = (swing_high + swing_low) / 2

        # 检查价格是否在50%位附近（误差<2%）
        if abs(bar.close - fifty_pct) / fifty_pct < 0.02:
            # 检查是否在此位置徘徊数天
            recent_closes = [b.close for b in self._bars[-5:]]
            near_fifty = sum(1 for c in recent_closes
                           if abs(c - fifty_pct) / fifty_pct < 0.03)
            if near_fifty >= 3:
                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.RETRACEMENT,
                    action=SignalAction.BUY,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(fifty_pct, 'long', 3),
                    confidence=0.8,
                    strategy_id=self.STRATEGY_ID,
                )
        return None


class GannLongRule8DoubleBottom(GannStrategyBase):
    """规则8：双底/三重底买入"""
    STRATEGY_ID = "s_v95_long_rule8_double"
    STRATEGY_NAME = "江恩做多-双底买入"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if self.detect_double_bottom(30):
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.DOUBLE_BOTTOM,
                action=SignalAction.BUY,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(bar.close, 'long', 3),
                confidence=0.85,
                strategy_id=self.STRATEGY_ID,
            )
        return None


class GannLongRule9ExhaustionGap(GannStrategyBase):
    """规则9：衰竭缺口与反转信号日买入"""
    STRATEGY_ID = "s_v95_long_rule9_exhaustion"
    STRATEGY_NAME = "江恩做多-衰竭缺口买入"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 5:
            return None

        prev = self._bars[-2]
        # 向下衰竭缺口
        if bar.low < prev.low and bar.close > prev.low:
            # 反转信号日：开盘新低，收盘最高
            if bar.open < prev.low and bar.close >= bar.high * 0.998:
                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.EXHAUSTION_GAP,
                    action=SignalAction.BUY,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(bar.low, 'long', 3),
                    confidence=0.9,
                    strategy_id=self.STRATEGY_ID,
                )
        return None
