#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/double_bottom.py

"""
双底交易策略 (DoubleBottomStrategy)
基于江恩理论：双底/三重底形态识别
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class DoubleBottomStrategy(BaseStrategy):
    """双底交易策略"""

    STRATEGY_ID: str = "S03"
    STRATEGY_NAME: str = "DoubleBottomStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'lookback_period': 20,
            'bottom_ratio': 0.98,
            'neckline_break_pct': 0.01,
            'confidence_threshold': 0.7
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['lookback_period'] + 5:
            return None

        df = bar.data.copy()
        recent_data = df.iloc[-self.params['lookback_period']:]
        
        pattern = self._detect_double_bottom(recent_data)
        
        if pattern and pattern['confirmed']:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=df.iloc[-1]['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.PATTERN
            )
        
        return None

    def _detect_double_bottom(self, df: pd.DataFrame) -> Dict:
        if len(df) < 10:
            return {'confirmed': False}
        
        lows = df['low'].rolling(window=3).min()
        low_indices = []
        
        for i in range(1, len(lows)-1):
            if lows[i] < lows[i-1] and lows[i] < lows[i+1]:
                low_indices.append(i)
        
        if len(low_indices) < 2:
            return {'confirmed': False}
        
        idx1, idx2 = low_indices[-2], low_indices[-1]
        low1, low2 = df.iloc[idx1]['low'], df.iloc[idx2]['low']
        
        if low2 < low1 * self.params['bottom_ratio']:
            return {'confirmed': False}
        
        neckline = df.iloc[idx1:idx2+1]['high'].max()
        latest_close = df.iloc[-1]['close']
        breakout_threshold = neckline * (1 + self.params['neckline_break_pct'])
        
        if latest_close >= breakout_threshold:
            return {'confirmed': True, 'low1': low1, 'low2': low2, 'neckline': neckline, 'breakout': True}
        
        return {'confirmed': False}