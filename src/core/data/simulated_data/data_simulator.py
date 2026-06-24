#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/simulated_data/data_simulator.py

"""
K线数据仿真模拟器

功能：
1. 提取原始K线数据的统计特征（均值、方差、自相关、协方差）
2. 使用高斯Copula生成具有相同统计特征的仿真数据
3. 确保仿真数据无法逆向还原原始数据，满足合规要求

设计原则：
- 统计一致性：仿真数据的统计特征与原始数据高度一致
- 形态保留：趋势、波动率聚类等宏观形态特征保留
- 不可逆性：无法通过算法还原原始数据
- 动态种子：每次生成不同的随机路径，但统计特征稳定
"""

import numpy as np
import pandas as pd
from typing import Dict, Optional
from scipy.linalg import cholesky
from src.core.utils.logger import logger


class KLineSimulator:
    """K线数据仿真模拟器"""

    def __init__(self, random_seed: Optional[int] = None):
        """
        初始化仿真器

        Args:
            random_seed: 随机种子，默认使用系统随机
        """
        self.random_seed = random_seed or int.from_bytes(
            np.random.bytes(4), byteorder='little'
        )
        self._rng = np.random.RandomState(self.random_seed)
        self._feature_cache = {}

    def extract_features(self, df: pd.DataFrame) -> Dict:
        """
        提取原始数据的统计特征

        Args:
            df: 原始K线DataFrame（包含open, high, low, close, volume）

        Returns:
            统计特征字典
        """
        if df.empty:
            raise ValueError("数据为空，无法提取特征")

        price_cols = ['open', 'high', 'low', 'close']
        returns = df[price_cols].pct_change().dropna()

        if returns.empty:
            raise ValueError("数据不足以计算收益率")

        # 协方差矩阵
        cov_matrix = returns.cov().values

        # 自相关
        autocorr = {}
        for col in price_cols:
            autocorr[col] = df[col].autocorr(lag=1) if len(df[col]) > 1 else 0.0

        # 边际分布参数
        marginals = {}
        for col in price_cols:
            series = df[col]
            marginals[col] = {
                'mean': float(series.mean()),
                'std': float(series.std()),
                'min': float(series.min()),
                'max': float(series.max())
            }

        price_range = {
            'min': float(df[price_cols].min().min()),
            'max': float(df[price_cols].max().max())
        }

        return {
            'cov_matrix': cov_matrix,
            'autocorr': autocorr,
            'marginals': marginals,
            'price_range': price_range,
            'returns_mean': returns.mean().values,
            'returns_std': returns.std().values,
            'n_bars': len(df),
            'price_cols': price_cols
        }

    def generate_simulated_data(self, features: Dict, n_bars: Optional[int] = None) -> pd.DataFrame:
        """
        基于统计特征生成仿真K线数据

        Args:
            features: 统计特征字典
            n_bars: 生成K线数量，默认使用原始数据行数

        Returns:
            仿真K线DataFrame
        """
        n_bars = n_bars or features.get('n_bars', 300)
        n_vars = 4

        # 1. 生成相关随机数（保持协方差结构）
        cov = features['cov_matrix']
        if cov.shape[0] != n_vars:
            cov = np.eye(n_vars) * 0.01
        else:
            cov = cov + np.eye(n_vars) * 1e-6

        try:
            L = cholesky(cov)
        except np.linalg.LinAlgError:
            logger.warning("协方差矩阵Cholesky分解失败，使用单位矩阵")
            L = np.eye(n_vars)

        Z = self._rng.normal(0, 1, (n_bars, n_vars))
        correlated_returns = Z @ L.T

        # 2. 调整到目标均值和标准差
        target_mean = features.get('returns_mean', np.zeros(n_vars))
        target_std = features.get('returns_std', np.ones(n_vars) * 0.01)

        if len(target_mean) != n_vars:
            target_mean = np.zeros(n_vars)
        if len(target_std) != n_vars:
            target_std = np.ones(n_vars) * 0.01

        correlated_returns = correlated_returns * target_std + target_mean

        # 3. 递归构建价格序列
        price_array = np.zeros((n_bars, n_vars))
        price_range = features['price_range']
        base_price = price_range['min'] + (price_range['max'] - price_range['min']) * self._rng.uniform(0.3, 0.7)

        autocorr = features.get('autocorr', {})

        for i in range(n_bars):
            if i == 0:
                for j in range(n_vars):
                    price_array[i, j] = base_price * (1 + correlated_returns[i, j])
            else:
                for j, col in enumerate(['open', 'high', 'low', 'close']):
                    col_autocorr = autocorr.get(col, 0.1)
                    prev_return = (price_array[i-1, j] - price_array[i-2, j]) / price_array[i-2, j] if i > 1 else 0
                    adjusted_return = correlated_returns[i, j] + col_autocorr * prev_return
                    price_array[i, j] = price_array[i-1, j] * (1 + adjusted_return)

            # 约束：high >= max(open, close), low <= min(open, close)
            price_array[i, 1] = max(price_array[i, 1], max(price_array[i, 0], price_array[i, 3]))
            price_array[i, 2] = min(price_array[i, 2], min(price_array[i, 0], price_array[i, 3]))

        # 4. 构建DataFrame
        df_sim = pd.DataFrame(price_array.round(2), columns=['open', 'high', 'low', 'close'])

        # 5. 成交量
        df_sim['volume'] = self._rng.lognormal(mean=np.log(1000), sigma=0.5, size=n_bars).astype(int)

        return df_sim