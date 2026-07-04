#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
江恩做空10规则策略

白皮书V9.5第五章原则4（做空 = 做多的镜像 + 规则10）：
规则1-9: 做多规则的镜像
规则10: 连续涨停板与最终最高价做空
"""

from typing import Optional
from src.strategies.gann_base import GannStrategyBase
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar


class GannShortRule1Resistance(GannStrategyBase):
    """规则1：老顶/老底阻力区卖出"""
    STRATEGY_ID = "s_v95_short_rule1_resistance"
    STRATEGY_NAME = "江恩做空-老顶阻力卖出"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 100:
            return None

        _, resistance = self.find_support_resistance(100)
        if not resistance:
            return None

        for r in resistance:
            if abs(bar.close - r) / r < 0.02:
                touches = sum(1 for b in self._bars[-50:]
                             if abs(b.high - r) / r < 0.02)
                if touches >= 4:
                    return None  # 第4次禁止卖空

                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.RDP_TOP,
                    action=SignalAction.SELL,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(bar.close, 'short', 3),
                    confidence=0.8,
                    strategy_id=self.STRATEGY_ID,
                )
        return None


class GannShortRule2TrendConfirm(GannStrategyBase):
    """规则2：趋势确认卖出"""
    STRATEGY_ID = "s_v95_short_rule2_trend"
    STRATEGY_NAME = "江恩做空-趋势确认卖出"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 50:
            return None

        recent_lows = [b.low for b in self._bars[-20:]]
        prev_lows = [b.low for b in self._bars[-50:-20]]

        if not prev_lows:
            return None

        support = min(prev_lows)
        if bar.close < support and bar.close < bar.open:
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.BREAKOUT,
                action=SignalAction.SELL,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(bar.close, 'short', 3),
                confidence=0.85,
                strategy_id=self.STRATEGY_ID,
            )
        return None


class GannShortRule6Breakdown(GannStrategyBase):
    """规则6：向下突破点追击"""
    STRATEGY_ID = "s_v95_short_rule6_breakdown"
    STRATEGY_NAME = "江恩做空-突破追空"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 50:
            return None

        if not self.detect_consolidation(8):
            return None

        lows = [b.low for b in self._bars[-50:]]
        support = min(lows)

        if bar.close < support:
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.BREAKOUT,
                action=SignalAction.SELL,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(support, 'short', 2),
                confidence=0.95,
                strategy_id=self.STRATEGY_ID,
            )
        return None


class GannShortRule10LimitUp(GannStrategyBase):
    """规则10：连续涨停板与最终最高价做空"""
    STRATEGY_ID = "s_v95_short_rule10_limit_up"
    STRATEGY_NAME = "江恩做空-涨停反转做空"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 3:
            return None

        prev1 = self._bars[-2]
        prev2 = self._bars[-3]

        # 条件1：连续2日涨停
        if not (prev1.close >= prev1.high * 0.99 and
                prev2.close >= prev2.high * 0.99):
            return None

        # 条件2：第2个涨停日形成高位反转
        if not (bar.open > prev1.high and
                bar.close < prev1.close and
                bar.close <= bar.low * 1.002):
            return None

        # 条件3：跳空缺口未回补
        if bar.open <= prev1.high:
            return None

        return TradingSignal(
            symbol=bar.symbol,
            signal_type=SignalType.RDP_TOP,
            action=SignalAction.SELL,
            price=bar.close,
            stop_loss=self.calculate_stop_loss(prev1.high, 'short', 2),
            confidence=0.95,
            strategy_id=self.STRATEGY_ID,
        )
