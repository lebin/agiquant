#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


import pandas as pd
import numpy as np
from typing import Dict, Optional

class FuturesSignalDetector:
    """期货信号检测器"""
    
    def __init__(self, config):
        self.config = config
        
    def detect_top_reversal_day(self, df: pd.DataFrame) -> int:
        """检测顶部反转信号日"""
        if len(df) < 2:
            return 0
        today = df.iloc[-1]
        yesterday = df.iloc[-2]
        if (today['open'] > yesterday['high'] and
            today['close'] < yesterday['close'] and
            today['close'] <= today['low'] * 1.002):
            return 1
        return 0
        
    def detect_bottom_reversal_day(self, df: pd.DataFrame) -> int:
        """检测底部反转信号日"""
        if len(df) < 2:
            return 0
        today = df.iloc[-1]
        yesterday = df.iloc[-2]
        if (today['open'] < yesterday['low'] and
            today['close'] > yesterday['close'] and
            today['close'] >= today['high'] * 0.998):
            return 1
        return 0
        
    def detect_double_bottom(self, df: pd.DataFrame, window: int = 20) -> int:
        """检测双底形态"""
        if len(df) < window:
            return 0
        # 寻找最近两个低点
        lows = df['low'].rolling(window).min()
        # 简化判断
        if len(lows) >= 2:
            if lows.iloc[-1] > lows.iloc[-2] * 0.98:
                # 更高的底部
                if df['close'].iloc[-1] > df['close'].iloc[-2]:
                    return 1
        return 0
        
    def detect_breakout(self, df: pd.DataFrame, lookback: int = 50) -> int:
        """检测突破老顶"""
        if len(df) < lookback:
            return 0
        recent_high = df['high'].iloc[-lookback:-1].max()
        if df['close'].iloc[-1] > recent_high * 1.01:
            return 1
        return 0
        
    def detect_exhaustion_gap(self, df: pd.DataFrame) -> int:
        """检测衰竭缺口"""
        if len(df) < 2:
            return 0
        # 向上衰竭缺口
        gap_up = df['open'].iloc[-1] > df['high'].iloc[-2]
        if gap_up and len(df) > 2:
            # 检查次日是否回补
            if df['low'].iloc[0] <= df['high'].iloc[-2]:
                return 1
        return 0
        
    def analyze(self, symbol: str, df: pd.DataFrame) -> Dict:
        """综合分析，返回信号"""
        signal = {'type': 'hold', 'confidence': 0.0}
        
        # 检查各种信号
        if self.detect_bottom_reversal_day(df):
            signal = {'type': 'buy', 'confidence': 0.9}
        elif self.detect_top_reversal_day(df):
            signal = {'type': 'sell', 'confidence': 0.9}
        elif self.detect_double_bottom(df):
            signal = {'type': 'buy', 'confidence': 0.7}
        elif self.detect_breakout(df):
            signal = {'type': 'buy', 'confidence': 0.8}
        elif self.detect_exhaustion_gap(df):
            signal = {'type': 'sell', 'confidence': 0.85}
            
        return signal