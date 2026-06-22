#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/breakout.py

"""
突破策略 (BreakoutStrategy)
基于江恩理论：突破老顶/老底
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class BreakoutStrategy(BaseStrategy):
    """突破策略"""

    STRATEGY_ID: str = "S04"
    STRATEGY_NAME: str = "BreakoutStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'lookback_period': 50,
            'breakout_pct': 0.01,
            'confidence_threshold': 0.6
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['lookback_period'] + 2:
            return None

        df = bar.data.copy()
        
        lookback_data = df.iloc[-self.params['lookback_period']:-1]
        recent_high = lookback_data['high'].max()
        recent_low = lookback_data['low'].min()
        
        latest = df.iloc[-1]
        
        if latest['close'] > recent_high * (1 + self.params['breakout_pct']):
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.BREAKOUT
            )
        elif latest['close'] < recent_low * (1 - self.params['breakout_pct']):
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.BREAKOUT
            )
        
        return None