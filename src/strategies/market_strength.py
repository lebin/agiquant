#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
市场强弱4阶段策略

白皮书V9.5第七章原则7：
- 四阶段预警：第四阶段通常是尾声
- 最强势形态：不断形成更高的底部，穿越前波反弹顶部
- 最弱势形态：不断形成更低的顶部，跌破前波下跌底部
"""

from typing import Optional
from src.strategies.gann_base import GannStrategyBase
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar


class MarketStrengthStrategy(GannStrategyBase):
    """市场强弱4阶段策略"""
    STRATEGY_ID = "s_v95_market_strength"
    STRATEGY_NAME = "市场强弱4阶段策略"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 60:
            return None

        # 计算近期高低点
        recent_highs = [b.high for b in self._bars[-20:]]
        prev_highs = [b.high for b in self._bars[-40:-20]]
        recent_lows = [b.low for b in self._bars[-20:]]
        prev_lows = [b.low for b in self._bars[-40:-20]]

        # 最强势形态：更高底部 + 穿越前反弹顶部
        if (min(recent_lows) > min(prev_lows) and
            bar.close > max(prev_highs)):
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.TREND_FOLLOW,
                action=SignalAction.BUY,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(bar.close, 'long', 3),
                confidence=0.9,
                strategy_id=self.STRATEGY_ID,
            )

        # 最弱势形态：更低顶部 + 跌破前下跌底部
        if (max(recent_highs) < max(prev_highs) and
            bar.close < min(prev_lows)):
            return TradingSignal(
                symbol=bar.symbol,
                signal_type=SignalType.TREND_FOLLOW,
                action=SignalAction.SELL,
                price=bar.close,
                stop_loss=self.calculate_stop_loss(bar.close, 'short', 3),
                confidence=0.9,
                strategy_id=self.STRATEGY_ID,
            )

        return None
