#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/rdp_top.py

"""
顶部反转信号日策略 (RDPTopStrategy)
基于江恩理论：当股票创新高后收盘在低位，表明主力正在派发
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class RDPTopStrategy(BaseStrategy):
    """顶部反转信号日策略"""

    STRATEGY_ID: str = "S05"
    STRATEGY_NAME: str = "RDPTopStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'lookback_period': 60,
            'close_to_low_ratio': 0.002,
            'confidence_threshold': 0.8
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['lookback_period'] + 2:
            return None

        df = bar.data.copy()
        
        recent_high = df.iloc[-self.params['lookback_period']:-1]['high'].max()
        
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        
        is_rdp_top = (
            curr['high'] >= recent_high and
            curr['open'] > prev['high'] and
            curr['close'] < prev['close'] and
            (curr['low'] - curr['close']) / curr['close'] <= self.params['close_to_low_ratio']
        )
        
        if is_rdp_top:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=curr['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.REVERSAL
            )
        
        return None