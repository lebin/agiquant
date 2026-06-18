#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/bar_generator.py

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
    """K线生成器（分钟/日线）"""

    FREQUENCY_MAP = {
        '1m': 1,
        '5m': 5,
        '15m': 15,
        '30m': 30,
        '60m': 60,
        '1d': 1440,
    }

    def __init__(self, frequency: str = '1d'):
        if frequency not in self.FREQUENCY_MAP:
            raise ValueError(f"不支持的周期: {frequency}")
        self.frequency = frequency

    def generate(self, df: pd.DataFrame, symbol: str) -> List[Bar]:
        """生成K线列表"""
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
        """将数据重采样到目标周期"""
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