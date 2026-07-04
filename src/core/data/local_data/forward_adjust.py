#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/forward_adjust.py

"""
前复权计算工具

基于《AgiQuant 本地K线数据使用规范》第十二章实现。
参考标准计算逻辑。

核心公式：
- 理论除权价 = 前收盘 × 10 / (10 + 每股送转股数) - 每股派息 / 10
- 复权因子 = 前收盘 / 理论除权价
- 前复权价格 = 原始价格 / 复权因子

数据格式（东方财富API）：
- eachBonus: 每10股派息金额（元）
- eachGiveShares: 每10股送转股数

适用品种：股票、基金（期货和指数不适用）
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from src.config.settings import settings
from src.core.utils.logger import logger


class ForwardAdjuster:
    """前复权计算器"""

    def __init__(self, equity_dir: str = None):
        self.equity_dir = Path(equity_dir or f"{settings.DATA_ROOT}/equity")
        self._equity_cache: Dict[str, List[dict]] = {}

    def adjust(self, df: pd.DataFrame, symbol: str,
               price_cols: List[str] = None) -> pd.DataFrame:
        """
        对DataFrame执行前复权计算

        Args:
            df: 原始K线DataFrame（必须有 DatetimeIndex 和 OHLCV 列）
            symbol: 品种代码（如 '000001', '510050'）
            price_cols: 需要复权的价格列（默认 ['open','high','low','close']）

        Returns:
            前复权后的DataFrame（原始数据不修改）
        """
        if df.empty:
            return df

        equity_records = self._load_equity(symbol)
        if not equity_records:
            return df

        if price_cols is None:
            price_cols = ['open', 'high', 'low', 'close']

        adj_factors = self._calculate_adj_factors(df, equity_records)
        if adj_factors is None:
            return df

        result = df.copy()
        for col in price_cols:
            if col in result.columns:
                result[col] = result[col] / adj_factors

        if 'amount' in result.columns:
            result['amount'] = result['amount'] * adj_factors
        if 'volume' in result.columns:
            result['volume'] = result['volume'] * adj_factors

        return result

    def _load_equity(self, symbol: str) -> List[dict]:
        """加载分红送股数据"""
        if symbol in self._equity_cache:
            return self._equity_cache[symbol]

        prefix = symbol[:3]
        equity_file = self.equity_dir / f"stock_equity_{prefix}.json"

        if not equity_file.exists():
            self._equity_cache[symbol] = []
            return []

        try:
            with open(equity_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            records = data.get(symbol, [])
            records = sorted(records, key=lambda r: r.get('exDate', ''))
            self._equity_cache[symbol] = records
            return records
        except Exception as e:
            logger.warning(f"加载分红数据失败: {symbol}, {e}")
            self._equity_cache[symbol] = []
            return []

    def _calculate_adj_factors(
        self, df: pd.DataFrame, equity_records: List[dict]
    ) -> Optional[pd.Series]:
        """
        计算前复权因子

        参考标准逻辑：
        1. 找到每个除权日的前一日收盘价（reg_close）
        2. 计算理论除权价：
           theoretical_ex_price = reg_close * 10 / (10 + eachGiveShares) - eachBonus / 10
        3. 复权因子 = reg_close / theoretical_ex_price
        4. 从后往前累积因子，除权日之前的所有价格除以累积因子
        """
        if df.empty or not equity_records:
            return None

        # 构建除权日期 → (eachBonus, eachGiveShares) 映射
        register_factors = {}
        df_dates = df.index.strftime('%Y%m%d').tolist()

        for rec in equity_records:
            ex_date = rec.get('exDate', '')
            each_bonus = float(rec.get('eachBonus', 0))
            each_give = float(rec.get('eachGiveShares', 0))

            if not ex_date or (each_bonus <= 0 and each_give <= 0):
                continue

            # 找除权日在DataFrame中的位置
            ex_idx_list = [i for i, d in enumerate(df_dates) if d == ex_date]
            if not ex_idx_list or ex_idx_list[0] == 0:
                continue

            ex_idx = ex_idx_list[0]
            reg_date = df_dates[ex_idx - 1]
            reg_close = df.iloc[ex_idx - 1]['close']

            if reg_close <= 0:
                continue

            # 计算理论除权价
            theoretical_ex_price = reg_close
            if each_give > 0:
                theoretical_ex_price = theoretical_ex_price * 10 / (10 + each_give)
            if each_bonus > 0:
                theoretical_ex_price = theoretical_ex_price - each_bonus / 10

            if theoretical_ex_price > 0:
                register_factors[reg_date] = reg_close / theoretical_ex_price

        if not register_factors:
            return None

        # 从后往前累积因子
        factors = [1.0] * len(df)
        cumulative = 1.0
        for i in range(len(df) - 1, -1, -1):
            if df_dates[i] in register_factors:
                cumulative *= register_factors[df_dates[i]]
            factors[i] = cumulative

        return pd.Series(factors, index=df.index)


def apply_forward_adjustment(
    df: pd.DataFrame, symbol: str, equity_dir: str = None
) -> pd.DataFrame:
    """便捷函数：对DataFrame执行前复权"""
    adj = ForwardAdjuster(equity_dir)
    return adj.adjust(df, symbol)
