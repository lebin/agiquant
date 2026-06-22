#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/data_generator.py

"""
数据生成器 - 生成模拟K线数据

功能：
1. 当本地 CSV 数据不存在时，生成模拟历史数据
2. 支持股票和期货品种
3. 生成的 K 线数据包含 open, high, low, close, volume

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 numpy 生成随机价格路径
- 生成的模拟数据符合 K 线基本规律
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict
import re


class DataGenerator:
    """数据生成器 - 生成模拟K线数据"""

    # 默认参数：价格、波动率、成交量
    DEFAULT_PARAMS = {
        # 期货品种
        'rb': {'price': 3800, 'volatility': 0.015, 'volume': 10000},
        'hc': {'price': 3700, 'volatility': 0.015, 'volume': 8000},
        'm': {'price': 3200, 'volatility': 0.012, 'volume': 8000},
        'y': {'price': 7500, 'volatility': 0.012, 'volume': 5000},
        'i': {'price': 800, 'volatility': 0.020, 'volume': 5000},
        'ag': {'price': 5500, 'volatility': 0.020, 'volume': 5000},
        'au': {'price': 450, 'volatility': 0.010, 'volume': 3000},
        'cu': {'price': 68000, 'volatility': 0.012, 'volume': 3000},
        'al': {'price': 19000, 'volatility': 0.012, 'volume': 3000},
        'zn': {'price': 22000, 'volatility': 0.015, 'volume': 3000},
        'TA': {'price': 5800, 'volatility': 0.012, 'volume': 5000},
        'MA': {'price': 2400, 'volatility': 0.015, 'volume': 5000},
        'SA': {'price': 2800, 'volatility': 0.015, 'volume': 5000},
        'IF': {'price': 4000, 'volatility': 0.015, 'volume': 20000},
        'IC': {'price': 5800, 'volatility': 0.018, 'volume': 15000},
        'IH': {'price': 2700, 'volatility': 0.015, 'volume': 15000},
        'sc': {'price': 550, 'volatility': 0.025, 'volume': 10000},
        'lc': {'price': 100000, 'volatility': 0.030, 'volume': 2000},
        'si': {'price': 13000, 'volatility': 0.020, 'volume': 3000},
        # 股票（A股）
        '000001': {'price': 15, 'volatility': 0.025, 'volume': 50000},
        '600000': {'price': 25, 'volatility': 0.020, 'volume': 30000},
        '510050': {'price': 3.0, 'volatility': 0.018, 'volume': 100000},
        '159919': {'price': 4.0, 'volatility': 0.018, 'volume': 80000},
    }

    def generate(self, symbol: str, frequency: str = "1d", n_bars: int = 500) -> pd.DataFrame:
        """
        生成模拟K线数据

        Args:
            symbol: 品种代码
            frequency: K线周期
            n_bars: 生成的K线数量

        Returns:
            pandas.DataFrame: 包含 open, high, low, close, volume 的K线数据
        """
        params = self._get_params(symbol)
        dates = self._generate_dates(frequency, n_bars)

        # 生成随机价格路径（几何布朗运动）
        returns = np.random.normal(0.0002, params['volatility'], n_bars)
        price = params['price'] * np.exp(np.cumsum(returns))

        # 生成 K 线
        df = pd.DataFrame({
            'open': price * (1 + np.random.normal(0, 0.002, n_bars)),
            'high': price * (1 + np.abs(np.random.normal(0.005, 0.003, n_bars))),
            'low': price * (1 - np.abs(np.random.normal(0.005, 0.003, n_bars))),
            'close': price,
            'volume': np.random.poisson(params['volume'], n_bars),
            'open_interest': np.random.poisson(params['volume'] * 2, n_bars),
        }, index=dates)

        # 修正：确保 high >= open, close, low
        df['open'] = df['open'].clip(df['low'] * 1.001, df['high'] * 0.999)
        df['close'] = df['close'].clip(df['low'] * 1.001, df['high'] * 0.999)
        df['high'] = df[['high', 'open', 'close']].max(axis=1)
        df['low'] = df[['low', 'open', 'close']].min(axis=1)

        # 保留两位小数（期货价格可能为小数）
        for col in ['open', 'high', 'low', 'close']:
            if col in df.columns:
                df[col] = df[col].round(2)

        return df

    def _get_params(self, symbol: str) -> Dict:
        """获取品种参数"""
        base_code = symbol.split('.')[0]
        base_code = re.sub(r'\d+', '', base_code)
        return self.DEFAULT_PARAMS.get(base_code, {
            'price': 100,
            'volatility': 0.020,
            'volume': 5000
        })

    def _generate_dates(self, frequency: str, n_bars: int):
        """生成日期序列"""
        end = datetime.now()
        freq_map = {
            '1d': timedelta(days=1),
            '1h': timedelta(hours=1),
            '1m': timedelta(minutes=1),
        }
        delta = freq_map.get(frequency, timedelta(days=1))
        start = end - delta * n_bars
        return pd.date_range(start=start, end=end, periods=n_bars)