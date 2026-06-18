#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/data_generator.py

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict
import re


class DataGenerator:
    """数据生成器 - 生成模拟K线数据"""

    DEFAULT_PARAMS = {
        'rb': {'price': 3800, 'volatility': 0.015, 'volume': 10000},
        'm': {'price': 3200, 'volatility': 0.012, 'volume': 8000},
        'ag': {'price': 5500, 'volatility': 0.020, 'volume': 5000},
        'au': {'price': 450, 'volatility': 0.010, 'volume': 3000},
        'IF': {'price': 4000, 'volatility': 0.015, 'volume': 20000},
        '000001': {'price': 15, 'volatility': 0.025, 'volume': 50000},
        '600000': {'price': 25, 'volatility': 0.020, 'volume': 30000},
        '510050': {'price': 3.0, 'volatility': 0.018, 'volume': 100000},
    }

    def generate(self, symbol: str, frequency: str = "1d", n_bars: int = 500) -> pd.DataFrame:
        """生成模拟K线数据"""
        params = self._get_params(symbol)
        dates = self._generate_dates(frequency, n_bars)

        returns = np.random.normal(0.0002, params['volatility'], n_bars)
        price = params['price'] * np.exp(np.cumsum(returns))

        df = pd.DataFrame({
            'open': price * (1 + np.random.normal(0, 0.002, n_bars)),
            'high': price * (1 + np.abs(np.random.normal(0.005, 0.003, n_bars))),
            'low': price * (1 - np.abs(np.random.normal(0.005, 0.003, n_bars))),
            'close': price,
            'volume': np.random.poisson(params['volume'], n_bars),
            'open_interest': np.random.poisson(params['volume'] * 2, n_bars),
        }, index=dates)

        df['open'] = df['open'].clip(df['low'] * 1.001, df['high'] * 0.999)
        df['close'] = df['close'].clip(df['low'] * 1.001, df['high'] * 0.999)
        df['high'] = df[['high', 'open', 'close']].max(axis=1)
        df['low'] = df[['low', 'open', 'close']].min(axis=1)

        return df

    def _get_params(self, symbol: str) -> Dict:
        base_code = symbol.split('.')[0]
        base_code = re.sub(r'\d+', '', base_code)
        return self.DEFAULT_PARAMS.get(base_code, {
            'price': 100,
            'volatility': 0.020,
            'volume': 5000
        })

    def _generate_dates(self, frequency: str, n_bars: int):
        end = datetime.now()
        freq_map = {
            '1d': timedelta(days=1),
            '1h': timedelta(hours=1),
            '1m': timedelta(minutes=1),
        }
        delta = freq_map.get(frequency, timedelta(days=1))
        start = end - delta * n_bars
        return pd.date_range(start=start, end=end, periods=n_bars)