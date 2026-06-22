#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/volume_confirmation.py

"""
成交量确认策略 (VolumeConfirmationStrategy)
基于江恩理论：成交量是趋势确认的重要辅助指标
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.core.strategy.base_strategy import BaseStrategy
from src.core.backtest.bar_generator import Bar


class VolumeConfirmationStrategy(BaseStrategy):
    """成交量确认策略 - 作为信号过滤器"""

    STRATEGY_ID: str = "S09"
    STRATEGY_NAME: str = "VolumeConfirmationStrategy"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = "Zheng Lie Bin"

    def get_default_params(self) -> Dict[str, Any]:
        return {
            'volume_ma_period': 20,
            'breakout_volume_ratio': 1.5,
            'retracement_volume_ratio': 0.8,
            'valid_signal_types': ['BREAKOUT', 'TREND_FOLLOW', 'PATTERN']
        }

    def on_bar(self, bar: Bar) -> Optional['TradingSignal']:
        return None

    def validate_signal(self, bar: Bar, signal) -> bool:
        if bar.data is None or len(bar.data) < self.params['volume_ma_period']:
            return True
        
        signal_type_str = signal.signal_type.name if hasattr(signal.signal_type, 'name') else str(signal.signal_type)
        
        if signal_type_str not in self.params['valid_signal_types']:
            return True
        
        df = bar.data.copy()
        df['volume_ma'] = df['volume'].rolling(window=self.params['volume_ma_period']).mean()
        
        latest = df.iloc[-1]
        volume_ratio = latest['volume'] / latest['volume_ma']
        
        if signal_type_str in ['BREAKOUT', 'TREND_FOLLOW']:
            return volume_ratio >= self.params['breakout_volume_ratio']
        
        if signal_type_str in ['RETRACEMENT']:
            return volume_ratio <= self.params['retracement_volume_ratio']
        
        return True