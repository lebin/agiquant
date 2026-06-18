#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_adapter.py

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.data.builtin_data.data_loader import BuiltinDataLoader
from src.core.data.builtin_data.realtime_fetcher import RealtimeFetcher
from src.core.utils.logger import logger


class BuiltinDataSource(BaseDataSource):
    """内置数据源适配器 - 开箱即用"""

    def __init__(self):
        self.loader = BuiltinDataLoader()
        self.fetcher = RealtimeFetcher()
        logger.info("内置数据源已初始化（开箱即用模式）")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        return self.loader.get_history(symbol, frequency, start_time, end_time, fields)

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        result = {}
        for symbol in symbols:
            result[symbol] = self.fetcher.get_quote(symbol)
        return result

    def check_health(self) -> bool:
        """健康检查"""
        return True

    def reconnect(self):
        """重新连接"""
        logger.info("内置数据源重连中...")
        self.fetcher = RealtimeFetcher()