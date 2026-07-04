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
    turnover_rate: float = 0
    oi_change: float = 0


class BarGenerator:
    """K线生成器 - 支持17种周期"""

    def __init__(self, base_frequency: str = "1m"):
        """
        初始化 K线生成器

        Args:
            base_frequency: 原始数据的最小粒度（默认1分钟）
        """
        self.base_frequency = base_frequency

    def generate(self, df: pd.DataFrame, symbol: str, target_freq) -> List[Bar]:
        """
        将原始数据聚合到目标周期

        Args:
            df: K线数据 DataFrame
            symbol: 品种代码
            target_freq: 目标周期（Frequency枚举 或 字符串如 "1d"）

        Returns:
            Bar 对象列表
        """
        if df.empty:
            return []

        # 兼容字符串和枚举
        if isinstance(target_freq, str):
            target_freq = Frequency(target_freq)

        # 标准化索引（确保最终是 DatetimeIndex）
        if not isinstance(df.index, pd.DatetimeIndex):
            # 查找第一个 DatetimeIndex 兼容的列
            datetime_col = None
            for col in ['datetime', 'date', 'Date', 'Datetime']:
                if col in df.columns:
                    datetime_col = col
                    break
            if datetime_col:
                df[datetime_col] = pd.to_datetime(df[datetime_col])
                df.set_index(datetime_col, inplace=True)
            elif isinstance(df.index, pd.DatetimeIndex):
                pass  # 已经是 DatetimeIndex
            else:
                # 尝试转换现有索引
                try:
                    df.index = pd.to_datetime(df.index)
                except Exception:
                    pass

        # 聚合到目标周期
        target_offset = target_freq.to_pandas_offset()

        # 构建聚合规则（只包含存在的列）
        agg_rules = {
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
        }
        if 'amount' in df.columns:
            agg_rules['amount'] = 'sum'
        if 'open_interest' in df.columns:
            agg_rules['open_interest'] = 'last'
        if 'turnover_rate' in df.columns:
            agg_rules['turnover_rate'] = 'last'
        if '仓差' in df.columns:
            agg_rules['仓差'] = 'last'

        resampled = df.resample(target_offset).agg(agg_rules)
        resampled = resampled.dropna()

        # 转换为 Bar 对象
        bars = []
        for idx, row in resampled.iterrows():
            bar = Bar(
                symbol=symbol,
                datetime=idx,
                open=float(row.get('open', 0)),
                high=float(row.get('high', 0)),
                low=float(row.get('low', 0)),
                close=float(row.get('close', 0)),
                volume=float(row.get('volume', 0)),
                open_interest=float(row.get('open_interest', 0)),
                amount=float(row.get('amount', 0)),
                turnover_rate=float(row.get('turnover_rate', 0) or 0),
                oi_change=float(row.get('仓差', 0) or 0)
            )
            bars.append(bar)

        return bars

    def resample(self, df: pd.DataFrame, target_frequency: str) -> pd.DataFrame:
        """将数据重采样到目标周期（只聚合存在的列，防止KeyError）"""
        target_freq = Frequency(target_frequency)
        agg_rules = {
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
        }
        # 仅当列存在时才加入聚合规则
        if 'amount' in df.columns:
            agg_rules['amount'] = 'sum'
        if 'open_interest' in df.columns:
            agg_rules['open_interest'] = 'last'
        if 'turnover_rate' in df.columns:
            agg_rules['turnover_rate'] = 'last'
        if '仓差' in df.columns:
            agg_rules['仓差'] = 'last'
        return df.resample(target_freq.to_pandas_offset()).agg(agg_rules).dropna()