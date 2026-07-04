#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
成交量验证策略

白皮书V9.5第六章原则6：
- 顶部放量：价格快速上涨到达高点时伴随成交量剧增
- 破位确认：窄幅区间停留后，放量跌破区间最低点
- 底部缩量：长期下跌之后成交量减少
- 恐慌底：暴跌中底部出现巨大成交量
"""

from typing import Optional
from src.strategies.gann_base import GannStrategyBase
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar


class VolumeConfirmationStrategy(GannStrategyBase):
    """成交量确认策略"""
    STRATEGY_ID = "s_v95_volume_confirm"
    STRATEGY_NAME = "成交量确认策略"

    def detect_signal(self, bar: Bar) -> Optional[TradingSignal]:
        if len(self._bars) < 30:
            return None

        avg_vol = sum(b.volume for b in self._bars[-30:-1]) / 29
        current_vol = bar.volume

        # 顶部放量后下跌
        if current_vol > avg_vol * 2:
            prev_high = max(b.high for b in self._bars[-5:])
            if bar.close < prev_high * 0.95:
                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.VOLUME_CONFIRM,
                    action=SignalAction.SELL,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(bar.close, 'short', 3),
                    confidence=0.8,
                    strategy_id=self.STRATEGY_ID,
                )

        # 底部缩量后反弹
        if current_vol < avg_vol * 0.5:
            prev_low = min(b.low for b in self._bars[-5:])
            if bar.close > prev_low * 1.02 and bar.close > bar.open:
                return TradingSignal(
                    symbol=bar.symbol,
                    signal_type=SignalType.VOLUME_CONFIRM,
                    action=SignalAction.BUY,
                    price=bar.close,
                    stop_loss=self.calculate_stop_loss(bar.close, 'long', 3),
                    confidence=0.75,
                    strategy_id=self.STRATEGY_ID,
                )

        return None
