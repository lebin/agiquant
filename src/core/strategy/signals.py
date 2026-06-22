#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/signals.py

"""
期货信号检测器

功能：
1. 检测顶部反转信号日
2. 检测底部反转信号日
3. 检测双底形态
4. 检测突破老顶
5. 检测衰竭缺口
6. 综合信号分析

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 pandas 进行技术分析
- 所有检测方法返回 0/1 或信号字典
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional


class FuturesSignalDetector:
    """期货信号检测器"""

    def __init__(self, config):
        """
        初始化信号检测器

        Args:
            config: 配置对象（包含策略参数）
        """
        self.config = config

    def detect_top_reversal_day(self, df: pd.DataFrame) -> int:
        """
        检测顶部反转信号日（RDP Top）

        条件：
        1. 开盘价 > 前一天最高价
        2. 收盘价 < 前一天收盘价
        3. 收盘价 <= 当天最低价 * 1.002（接近最低价）

        Args:
            df: K线数据

        Returns:
            1: 检测到信号, 0: 未检测到
        """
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
        """
        检测底部反转信号日（RDP Bottom）

        条件：
        1. 开盘价 < 前一天最低价
        2. 收盘价 > 前一天收盘价
        3. 收盘价 >= 当天最高价 * 0.998（接近最高价）

        Args:
            df: K线数据

        Returns:
            1: 检测到信号, 0: 未检测到
        """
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
        """
        检测双底形态

        条件：
        1. 最近 window 根 K 线中形成两个低点
        2. 第二个低点 > 第一个低点 * 0.98
        3. 当前收盘价 > 前一根收盘价

        Args:
            df: K线数据
            window: 回看窗口

        Returns:
            1: 检测到信号, 0: 未检测到
        """
        if len(df) < window:
            return 0

        lows = df['low'].rolling(window).min()

        if len(lows) >= 2:
            if lows.iloc[-1] > lows.iloc[-2] * 0.98:
                if df['close'].iloc[-1] > df['close'].iloc[-2]:
                    return 1

        return 0

    def detect_breakout(self, df: pd.DataFrame, lookback: int = 50) -> int:
        """
        检测突破老顶

        条件：
        1. 当前收盘价 > 最近 lookback 根 K 线最高价 * 1.01

        Args:
            df: K线数据
            lookback: 回看窗口

        Returns:
            1: 检测到信号, 0: 未检测到
        """
        if len(df) < lookback:
            return 0

        recent_high = df['high'].iloc[-lookback:-1].max()
        if df['close'].iloc[-1] > recent_high * 1.01:
            return 1

        return 0

    def detect_exhaustion_gap(self, df: pd.DataFrame) -> int:
        """
        检测衰竭缺口

        条件：
        1. 出现向上跳空缺口（开盘价 > 前一天最高价）
        2. 第二天最低价 <= 前一天最高价（缺口回补）

        Args:
            df: K线数据

        Returns:
            1: 检测到信号, 0: 未检测到
        """
        if len(df) < 2:
            return 0

        gap_up = df['open'].iloc[-1] > df['high'].iloc[-2]

        if gap_up and len(df) > 2:
            # 检查缺口是否被回补
            if df['low'].iloc[0] <= df['high'].iloc[-2]:
                return 1

        return 0

    def analyze(self, symbol: str, df: pd.DataFrame) -> Dict:
        """
        综合分析，返回信号

        Args:
            symbol: 品种代码
            df: K线数据

        Returns:
            信号字典: {'type': 'buy'/'sell'/'hold', 'confidence': float}
        """
        signal = {'type': 'hold', 'confidence': 0.0}

        # 优先级：反转信号日 > 衰竭缺口 > 双底 > 突破
        if self.detect_bottom_reversal_day(df):
            signal = {'type': 'buy', 'confidence': 0.9}
        elif self.detect_top_reversal_day(df):
            signal = {'type': 'sell', 'confidence': 0.9}
        elif self.detect_exhaustion_gap(df):
            signal = {'type': 'sell', 'confidence': 0.85}
        elif self.detect_double_bottom(df):
            signal = {'type': 'buy', 'confidence': 0.7}
        elif self.detect_breakout(df):
            signal = {'type': 'buy', 'confidence': 0.8}

        return signal