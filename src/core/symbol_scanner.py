#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/symbol_scanner.py

"""
品种扫描器 - 多因子品种优选

功能：
1. 全市场品种扫描
2. 多因子综合评分
3. 品种排名

设计原则：
- 支持多种因子（趋势、动量、形态、成交量等）
- 综合评分排序
- 返回 Top N 品种
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from src.core.data.data_source_factory import DataSourceFactory
from src.core.utils.logger import logger


class SymbolRank:
    """品种排名"""
    def __init__(self, symbol: str, total_score: float, scores: Dict[str, float]):
        self.symbol = symbol
        self.total_score = total_score
        self.scores = scores

    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'total_score': self.total_score,
            'scores': self.scores
        }


class SymbolScanner:
    """品种扫描器 - 多因子品种优选"""

    def __init__(self):
        """初始化品种扫描器"""
        self.data_source_factory = DataSourceFactory()
        self.factors = {
            'trend': self._calc_trend_factor,
            'momentum': self._calc_momentum_factor,
            'volume': self._calc_volume_factor,
            'volatility': self._calc_volatility_factor,
        }

    def scan(self, symbols: List[str], top_n: int = 10) -> List[SymbolRank]:
        """扫描品种，返回排名靠前的品种"""
        results = []

        for symbol in symbols:
            try:
                data_source = self.data_source_factory.get_data_source(symbol)
                df = data_source.get_history(symbol, frequency='1d', limit=60)

                if df.empty or len(df) < 30:
                    continue

                scores = {}
                for name, func in self.factors.items():
                    scores[name] = func(df)

                total_score = sum(scores.values()) / len(scores)
                results.append(SymbolRank(symbol, total_score, scores))

            except Exception as e:
                logger.debug(f"扫描品种失败 {symbol}: {e}")

        results.sort(key=lambda x: x.total_score, reverse=True)
        return results[:top_n]

    def _calc_trend_factor(self, df: pd.DataFrame) -> float:
        """趋势因子 - 判断趋势方向和强度"""
        try:
            ma20 = df['close'].rolling(20).mean()
            ma50 = df['close'].rolling(50).mean()

            if len(ma20) < 50:
                return 0

            if ma20.iloc[-1] > ma50.iloc[-1]:
                return (ma20.iloc[-1] - ma50.iloc[-1]) / ma50.iloc[-1]
            else:
                return (ma20.iloc[-1] - ma50.iloc[-1]) / ma50.iloc[-1]
        except:
            return 0

    def _calc_momentum_factor(self, df: pd.DataFrame) -> float:
        """动量因子 - 计算收益率"""
        try:
            if len(df) < 20:
                return 0
            return (df['close'].iloc[-1] - df['close'].iloc[-20]) / df['close'].iloc[-20]
        except:
            return 0

    def _calc_volume_factor(self, df: pd.DataFrame) -> float:
        """成交量因子 - 判断成交量异常"""
        try:
            if len(df) < 20:
                return 0
            avg_volume = df['volume'].tail(20).mean()
            last_volume = df['volume'].iloc[-1]
            ratio = last_volume / avg_volume if avg_volume > 0 else 1
            return ratio if df['close'].iloc[-1] > df['close'].iloc[-2] else -ratio
        except:
            return 0

    def _calc_volatility_factor(self, df: pd.DataFrame) -> float:
        """波动率因子 - 波动率适中为宜"""
        try:
            if len(df) < 20:
                return 0
            returns = df['close'].pct_change().dropna()
            vol = returns.std() * np.sqrt(252)
            return 1 / (vol + 0.01)  # 波动率越低，分数越高
        except:
            return 0