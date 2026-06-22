#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/exhaustion_gap.py

"""
衰竭缺口策略 (ExhaustionGapStrategy)
基于江恩理论：长期上涨或下跌后的缺口往往会被回补
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class ExhaustionGapStrategy(BaseStrategy):
    """衰竭缺口策略"""

    STRATEGY_ID: str = "S07"
    STRATEGY_NAME: str = "ExhaustionGapStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'trend_period': 30,
            'trend_threshold': 0.05,
            'confidence_threshold': 0.75
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['trend_period'] + 3:
            return None

        df = bar.data.copy()
        
        if self._detect_upward_exhaustion_gap(df):
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=df.iloc[-1]['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.GAP
            )
        
        if self._detect_downward_exhaustion_gap(df):
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=df.iloc[-1]['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.GAP
            )
        
        return None

    def _detect_upward_exhaustion_gap(self, df: pd.DataFrame) -> bool:
        recent_data = df.iloc[-self.params['trend_period']-2:-2]
        if len(recent_data) < self.params['trend_period']:
            return False
        
        start_price = recent_data.iloc[0]['close']
        end_price = recent_data.iloc[-1]['close']
        if (end_price - start_price) / start_price < self.params['trend_threshold']:
            return False
        
        gap_day = df.iloc[-2]
        prev_day = df.iloc[-3]
        if gap_day['open'] <= prev_day['high']:
            return False
        
        today = df.iloc[-1]
        if today['low'] > prev_day['high']:
            return False
        
        return True

    def _detect_downward_exhaustion_gap(self, df: pd.DataFrame) -> bool:
        recent_data = df.iloc[-self.params['trend_period']-2:-2]
        if len(recent_data) < self.params['trend_period']:
            return False
        
        start_price = recent_data.iloc[0]['close']
        end_price = recent_data.iloc[-1]['close']
        if (start_price - end_price) / start_price < self.params['trend_threshold']:
            return False
        
        gap_day = df.iloc[-2]
        prev_day = df.iloc[-3]
        if gap_day['open'] >= prev_day['low']:
            return False
        
        today = df.iloc[-1]
        if today['high'] < prev_day['low']:
            return False
        
        return True