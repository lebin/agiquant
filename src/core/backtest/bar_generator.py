#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/bar_generator.py

"""
K线生成器

功能：
1. 从 DataFrame 生成 Bar 对象列表
2. 数据重采样（支持17种周期）
3. 支持周期聚合

设计原则：
- 支持多种周期（tick, 1m, 3m, 5m, 15m, 30m, 45m, 1h, 2h, 4h, 6h, 12h, 1d, 1w, 1M, 3M, 1Y）
- 使用 dataclass 定义 Bar 对象
"""

import pandas as pd
from typing import List, Dict, Optional
from dataclasses import dataclass
from src.core.utils.constants import Frequency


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
    amount: float = 0


class BarGenerator:
    """K线生成器 - 支持17种周期"""

    def __init__(self, base_frequency: str = "1m"):
        """
        初始化 K线生成器

        Args:
            base_frequency: 原始数据的最小粒度（默认1分钟）
        """
        self.base_frequency = base_frequency

    def generate(self, df: pd.DataFrame, symbol: str, target_freq: Frequency) -> List[Bar]:
        """
        将原始数据聚合到目标周期

        Args:
            df: K线数据 DataFrame
            symbol: 品种代码
            target_freq: 目标周期（Frequency枚举）

        Returns:
            Bar 对象列表
        """
        if df.empty:
            return []

        # 标准化索引
        if 'datetime' not in df.columns and df.index.name != 'datetime':
            if isinstance(df.index, pd.DatetimeIndex):
                df = df.reset_index()
                df.rename(columns={'index': 'datetime'}, inplace=True)

        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)

        # 聚合到目标周期
        target_offset = target_freq.to_pandas_offset()

        resampled = df.resample(target_offset).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
            'amount': 'sum' if 'amount' in df.columns else 'sum',
            'open_interest': 'last' if 'open_interest' in df.columns else None
        })
        resampled = resampled.dropna()

        # 转换为 Bar 对象
        bars = []
        for idx, row in resampled.iterrows():
            bar = Bar(
                symbol=symbol,
                datetime=idx,
                open=float(row['open']),
                high=float(row['high']),
                low=float(row['low']),
                close=float(row['close']),
                volume=float(row['volume']) if 'volume' in row else 0,
                open_interest=float(row['open_interest']) if 'open_interest' in row and row['open_interest'] is not None else 0,
                amount=float(row['amount']) if 'amount' in row else 0
            )
            bars.append(bar)

        return bars

    def resample(self, df: pd.DataFrame, target_frequency: str) -> pd.DataFrame:
        """将数据重采样到目标周期"""
        target_freq = Frequency(target_frequency)
        return df.resample(target_freq.to_pandas_offset()).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
            'amount': 'sum',
            'open_interest': 'last'
        }).dropna()