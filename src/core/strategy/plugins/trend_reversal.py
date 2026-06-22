#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/trend_reversal.py

"""
趋势反转策略 (TrendReversalStrategy)
基于江恩理论：当 20 日均线跌破 50 日均线且出现顶部反转信号日时，平多并反手做空
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class TrendReversalStrategy(BaseStrategy):
    """趋势反转策略"""

    STRATEGY_ID: str = "S02"
    STRATEGY_NAME: str = "TrendReversalStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'ma_short': 20,
            'ma_long': 50,
            'confidence_threshold': 0.65
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['ma_long'] + 2:
            return None

        df = bar.data.copy()
        
        df['ma_short'] = df['close'].rolling(window=self.params['ma_short']).mean()
        df['ma_long'] = df['close'].rolling(window=self.params['ma_long']).mean()
        
        df['golden_cross'] = (df['ma_short'].shift(1) <= df['ma_long'].shift(1)) & (df['ma_short'] > df['ma_long'])
        df['death_cross'] = (df['ma_short'].shift(1) >= df['ma_long'].shift(1)) & (df['ma_short'] < df['ma_long'])
        
        latest = df.iloc[-1]
        
        is_top_reversal = self._is_top_reversal_day(df.iloc[-2], df.iloc[-1])
        is_bottom_reversal = self._is_bottom_reversal_day(df.iloc[-2], df.iloc[-1])
        
        if latest['golden_cross'] and is_bottom_reversal:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.REVERSAL
            )
        elif latest['death_cross'] and is_top_reversal:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.REVERSAL
            )
        
        return None

    def _is_top_reversal_day(self, prev_day: pd.Series, curr_day: pd.Series) -> bool:
        try:
            gap = (curr_day['low'] - curr_day['close']) / curr_day['close']
            return (curr_day['open'] > prev_day['high'] and
                    curr_day['close'] < prev_day['close'] and
                    gap <= 0.002)
        except Exception:
            return False

    def _is_bottom_reversal_day(self, prev_day: pd.Series, curr_day: pd.Series) -> bool:
        try:
            gap = (curr_day['high'] - curr_day['close']) / curr_day['close']
            return (curr_day['open'] < prev_day['low'] and
                    curr_day['close'] > prev_day['close'] and
                    gap <= 0.002)
        except Exception:
            return False