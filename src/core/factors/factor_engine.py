#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/factors/factor_engine.py

"""
因子计算引擎

功能：
1. 计算因子值（支持缓存）
2. 批量计算多个因子
3. 因子值标准化

设计原则：
- LRU缓存避免重复计算
- 支持DataFrame输入
- 返回Series或DataFrame
"""

import pandas as pd
import hashlib
import json
from functools import lru_cache
from typing import Dict, List, Optional, Union
from src.core.factors.factor_registry import FactorRegistry
from src.core.utils.logger import logger


class FactorEngine:
    """因子计算引擎"""

    def __init__(self, cache_size: int = 512):
        """
        初始化因子计算引擎

        Args:
            cache_size: LRU缓存大小
        """
        self.registry = FactorRegistry()
        self.cache_size = cache_size

    def _generate_cache_key(self, factor_name: str, symbol: str,
                           start_date: str, end_date: str,
                           params: Dict) -> str:
        """生成缓存键"""
        data = f"{factor_name}:{symbol}:{start_date}:{end_date}:{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(data.encode()).hexdigest()

    def calculate(self, df: pd.DataFrame, factor_name: str,
                  **kwargs) -> pd.Series:
        """
        计算因子值

        Args:
            df: K线DataFrame
            factor_name: 因子名称
            **kwargs: 因子参数

        Returns:
            因子值Series
        """
        # 获取因子函数
        func = self.registry.get_func(factor_name)
        if func is None:
            raise ValueError(f"因子未注册: {factor_name}")

        try:
            result = func(df, **kwargs)
            if isinstance(result, pd.Series):
                return result
            elif isinstance(result, pd.DataFrame):
                return result.iloc[:, 0] if result.shape[1] > 0 else pd.Series()
            else:
                # 尝试转换为Series
                return pd.Series(result, index=df.index)
        except Exception as e:
            logger.error(f"计算因子失败 {factor_name}: {e}")
            raise

    def calculate_batch(self, df: pd.DataFrame,
                        factor_names: List[str],
                        params_dict: Dict[str, Dict] = None) -> pd.DataFrame:
        """
        批量计算多个因子

        Args:
            df: K线DataFrame
            factor_names: 因子名称列表
            params_dict: 各因子参数

        Returns:
            因子值DataFrame
        """
        params_dict = params_dict or {}
        result = pd.DataFrame(index=df.index)

        for name in factor_names:
            params = params_dict.get(name, {})
            try:
                result[name] = self.calculate(df, name, **params)
            except Exception as e:
                logger.error(f"批量计算因子失败 {name}: {e}")
                result[name] = pd.Series(index=df.index)

        return result

    def standardize(self, series: pd.Series, method: str = 'zscore') -> pd.Series:
        """
        标准化因子值

        Args:
            series: 因子值Series
            method: 'zscore' | 'minmax' | 'rank'

        Returns:
            标准化后的Series
        """
        if series.empty or series.isna().all():
            return series

        if method == 'zscore':
            return (series - series.mean()) / (series.std() + 1e-8)
        elif method == 'minmax':
            return (series - series.min()) / (series.max() - series.min() + 1e-8)
        elif method == 'rank':
            return series.rank(pct=True)
        else:
            raise ValueError(f"不支持的标准化方法: {method}")