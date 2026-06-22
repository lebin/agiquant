#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/fifty_percent.py

"""
50%回调策略 (FiftyPercentRetracementStrategy)
基于江恩理论：50% 回调位是最安全的入场点之一
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class FiftyPercentRetracementStrategy(BaseStrategy):
    """50%回调策略"""

    STRATEGY_ID: str = "S08"
    STRATEGY_NAME: str = "FiftyPercentRetracementStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'lookback_period': 20,
            'mid_range_pct': 0.02,
            'volume_threshold': 0.8,
            'confidence_threshold': 0.55
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['lookback_period'] + 5:
            return None

        df = bar.data.copy()
        
        lookback_data = df.iloc[-self.params['lookback_period']:-1]
        recent_high = lookback_data['high'].max()
        recent_low = lookback_data['low'].min()
        
        mid_point = (recent_high + recent_low) / 2
        
        latest = df.iloc[-1]
        
        price_range = mid_point * self.params['mid_range_pct']
        is_near_mid = abs(latest['close'] - mid_point) <= price_range
        
        if not is_near_mid:
            return None
        
        df['volume_ma'] = df['volume'].rolling(window=20).mean()
        volume_ratio = latest['volume'] / df.iloc[-1]['volume_ma']
        
        if volume_ratio >= self.params['volume_threshold']:
            return None
        
        df['ma_short'] = df['close'].rolling(window=10).mean()
        df['ma_long'] = df['close'].rolling(window=30).mean()
        
        if df.iloc[-1]['ma_short'] > df.iloc[-1]['ma_long']:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.RETRACEMENT
            )
        elif df.iloc[-1]['ma_short'] < df.iloc[-1]['ma_long']:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.RETRACEMENT
            )
        
        return None