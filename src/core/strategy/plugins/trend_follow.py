#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/trend_follow.py

"""
趋势跟随策略 (TrendFollowStrategy)
基于江恩理论：顺势交易规则
当 20 日均线 > 50 日均线且 ADX > 25 时，只做多；反之只做空
"""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar
from src.core.models.signal import SignalAction, SignalType


class TrendFollowStrategy(BaseStrategy):
    """趋势跟随策略"""

    STRATEGY_ID: str = "S01"
    STRATEGY_NAME: str = "TrendFollowStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'ma_short': 20,
            'ma_long': 50,
            'adx_period': 14,
            'adx_threshold': 25,
            'confidence_threshold': 0.6
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        if bar.data is None or len(bar.data) < self.params['ma_long'] + self.params['adx_period']:
            return None

        df = bar.data.copy()
        
        df['ma_short'] = df['close'].rolling(window=self.params['ma_short']).mean()
        df['ma_long'] = df['close'].rolling(window=self.params['ma_long']).mean()
        
        df = self._calculate_adx(df, self.params['adx_period'])
        
        latest = df.iloc[-1]
        
        is_up_trend = latest['ma_short'] > latest['ma_long'] and latest['ADX'] > self.params['adx_threshold']
        is_down_trend = latest['ma_short'] < latest['ma_long'] and latest['ADX'] > self.params['adx_threshold']
        
        if is_up_trend:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.TREND_FOLLOW
            )
        elif is_down_trend:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=latest['close'],
                confidence=self.params['confidence_threshold'],
                signal_type=SignalType.TREND_FOLLOW
            )
        
        return None

    def _calculate_adx(self, df: pd.DataFrame, period: int) -> pd.DataFrame:
        high = df['high']
        low = df['low']
        close = df['close']
        
        df['up_move'] = high - high.shift(1)
        df['down_move'] = low.shift(1) - low
        
        df['plus_dm'] = np.where((df['up_move'] > df['down_move']) & (df['up_move'] > 0), df['up_move'], 0)
        df['minus_dm'] = np.where((df['down_move'] > df['up_move']) & (df['down_move'] > 0), df['down_move'], 0)
        
        df['tr1'] = high - low
        df['tr2'] = abs(high - close.shift(1))
        df['tr3'] = abs(low - close.shift(1))
        df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        
        df['atr'] = df['tr'].rolling(window=period).mean()
        df['plus_di'] = (df['plus_dm'].rolling(window=period).sum() / df['atr']) * 100
        df['minus_di'] = (df['minus_dm'].rolling(window=period).sum() / df['atr']) * 100
        
        df['dx'] = (abs(df['plus_di'] - df['minus_di']) / (df['plus_di'] + df['minus_di'])) * 100
        df['ADX'] = df['dx'].rolling(window=period).mean()
        
        return df