#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/data_loader.py

"""
回测数据加载器

功能：
1. 从数据源加载回测数据
2. 支持日期范围筛选
3. 支持不同周期

设计原则：
- 使用数据源工厂获取数据源
- 支持内置数据源和第三方数据源
"""

import pandas as pd
from typing import Optional
from src.core.data.data_source_factory import DataSourceFactory
from src.core.utils.logger import logger


class BacktestDataLoader:
    """回测数据加载器"""

    def __init__(self, data_source_factory: DataSourceFactory):
        """
        初始化回测数据加载器

        Args:
            data_source_factory: 数据源工厂
        """
        self.data_source_factory = data_source_factory

    def load_data(self, symbol: str, start_date: str, end_date: str,
                  frequency: str = '1d') -> pd.DataFrame:
        """
        加载回测数据

        Args:
            symbol: 品种代码
            start_date: 开始日期
            end_date: 结束日期
            frequency: K线周期

        Returns:
            K线数据 DataFrame
        """
        data_source = self.data_source_factory.get_data_source(symbol)
        df = data_source.get_history(
            symbol=symbol,
            frequency=frequency,
            start_time=start_date,
            end_time=end_date
        )

        if df.empty:
            logger.warning(f"回测数据为空: {symbol}")

        return df