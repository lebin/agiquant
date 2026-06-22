#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/bar_generator.py

"""
K线生成器

功能：
1. 从 DataFrame 生成 Bar 对象列表
2. 数据重采样（分钟/日线转换）

设计原则：
- 支持多种周期（1m, 5m, 15m, 30m, 60m, 1d）
- 使用 dataclass 定义 Bar 对象
"""

import pandas as pd
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class Bar:
    """K线数据对象"""
    symbol: str
    datetime: pd.Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: float
    open_interest: float = 0


class BarGenerator:
    """K线生成器"""

    FREQUENCY_MAP = {
        '1m': 1,
        '5m': 5,
        '15m': 15,
        '30m': 30,
        '60m': 60,
        '1d': 1440,
    }

    def __init__(self, frequency: str = '1d'):
        """
        初始化 K线生成器

        Args:
            frequency: K线周期
        """
        if frequency not in self.FREQUENCY_MAP:
            raise ValueError(f"不支持的周期: {frequency}")
        self.frequency = frequency

    def generate(self, df: pd.DataFrame, symbol: str) -> List[Bar]:
        """
        生成K线列表

        Args:
            df: K线数据 DataFrame
            symbol: 品种代码

        Returns:
            Bar 对象列表
        """
        bars = []
        for idx, row in df.iterrows():
            bar = Bar(
                symbol=symbol,
                datetime=idx,
                open=row.get('open', 0),
                high=row.get('high', 0),
                low=row.get('low', 0),
                close=row.get('close', 0),
                volume=row.get('volume', 0),
                open_interest=row.get('open_interest', 0)
            )
            bars.append(bar)
        return bars

    def resample(self, df: pd.DataFrame, target_frequency: str) -> pd.DataFrame:
        """
        将数据重采样到目标周期

        Args:
            df: 原始数据
            target_frequency: 目标周期

        Returns:
            重采样后的 DataFrame
        """
        if target_frequency not in self.FREQUENCY_MAP:
            raise ValueError(f"不支持的周期: {target_frequency}")

        resampled = df.resample(target_frequency).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
            'open_interest': 'last'
        }).dropna()

        return resampled