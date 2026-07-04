#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/volatility_calculator.py

"""
VI波动率自适应计算

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
- 使用ATR(14)或历史波动率计算VI
- VI越高，仓位越小（反比关系）
- VI超过阈值时自动缩减仓位
"""

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from src.core.utils.logger import logger


@dataclass
class VISnapshot:
    """波动率快照"""
    symbol: str
    vi_value: float
    atr_value: float
    position_factor: float


class VolatilityAdaptiveCalculator:
    """VI波动率自适应计算

    规范第六章6.2节：
    - VI = 20日ATR / 60日ATR
    - VI越高，仓位越小（反比关系）
    - VI超过阈值时自动缩减仓位
    """

    def __init__(
        self,
        short_atr_period: int = 20,
        long_atr_period: int = 60,
        vi_threshold: float = 0.03,
    ):
        self.short_atr_period = short_atr_period
        self.long_atr_period = long_atr_period
        self.vi_threshold = vi_threshold

    def calculate_vi(self, prices: pd.DataFrame) -> float:
        """计算波动率指数 (Volatility Index)

        规范第六章6.2节：VI = 20日ATR / 60日ATR

        Args:
            prices: 价格DataFrame，需包含 high, low, close 列

        Returns:
            VI值（0-1之间）
        """
        if prices is None or len(prices) < self.long_atr_period + 1:
            logger.warning("价格数据不足，无法计算VI")
            return 0.0

        try:
            high = prices['high']
            low = prices['low']
            close = prices['close']

            # True Range
            tr = pd.concat([
                high - low,
                abs(high - close.shift(1)),
                abs(low - close.shift(1))
            ], axis=1).max(axis=1)

            # 20日ATR / 60日ATR（规范6.2节公式）
            atr_short = tr.rolling(self.short_atr_period).mean()
            atr_long = tr.rolling(self.long_atr_period).mean()

            if atr_long.iloc[-1] > 0:
                vi = float(atr_short.iloc[-1] / atr_long.iloc[-1])
            else:
                vi = 0.0

            return vi
        except Exception as e:
            logger.error(f"VI计算失败: {e}")
            return 0.0

        try:
            high = prices['high']
            low = prices['low']
            close = prices['close']

            # True Range
            tr = pd.concat([
                high - low,
                abs(high - close.shift(1)),
                abs(low - close.shift(1))
            ], axis=1).max(axis=1)

            # ATR
            atr = tr.rolling(self.atr_period).mean()

            # VI = ATR / 收盘价
            vi = atr.iloc[-1] / close.iloc[-1] if close.iloc[-1] > 0 else 0.0

            return float(vi)
        except Exception as e:
            logger.error(f"VI计算失败: {e}")
            return 0.0

    def calculate_position_factor(self, vi: float) -> float:
        """根据VI计算仓位调整因子

        规则：
        - VI < 阈值 → 因子 = 1.0（满仓）
        - VI >= 阈值 → 因子 = 阈值 / VI（反比缩减）

        Args:
            vi: 波动率指数

        Returns:
            仓位调整因子（0-1之间）
        """
        if vi < 0:
            return 1.0
        if vi < self.vi_threshold:
            return 1.0
        return self.vi_threshold / vi

    def get_snapshot(self, symbol: str, prices: pd.DataFrame) -> VISnapshot:
        """获取波动率快照"""
        vi = self.calculate_vi(prices)
        factor = self.calculate_position_factor(vi)

        # 计算ATR（短期）
        atr = 0.0
        if prices is not None and len(prices) >= self.short_atr_period + 1:
            try:
                high = prices['high']
                low = prices['low']
                close = prices['close']
                tr = pd.concat([
                    high - low,
                    abs(high - close.shift(1)),
                    abs(low - close.shift(1))
                ], axis=1).max(axis=1)
                atr = float(tr.rolling(self.short_atr_period).mean().iloc[-1])
            except Exception:
                pass

        return VISnapshot(
            symbol=symbol,
            vi_value=vi,
            atr_value=atr,
            position_factor=factor,
        )
