#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_adapter.py

"""
内置数据源适配器 - 开箱即用

功能：
1. 从本地 CSV 加载历史数据（若不存在则生成模拟数据）
2. 从公开 API 获取实时行情（新浪/腾讯）
3. 无第三方依赖，开箱即用

设计原则：
- 不依赖任何第三方数据源 SDK
- 作为所有第三方数据源的备选方案
- 启动时自动初始化，无需认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.data.builtin_data.data_loader import BuiltinDataLoader
from src.core.data.builtin_data.realtime_fetcher import RealtimeFetcher
from src.core.utils.logger import logger


class BuiltinDataSource(BaseDataSource):
    """内置数据源适配器 - 开箱即用"""

    def __init__(self):
        """初始化内置数据源"""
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
        """健康检查（始终返回 True）"""
        return True

    def reconnect(self):
        """重新连接（无操作）"""
        logger.info("内置数据源重连中...")
        self.fetcher = RealtimeFetcher()