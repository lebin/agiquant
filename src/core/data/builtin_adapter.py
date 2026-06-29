#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_adapter.py

"""
内置数据源适配器 - 无外部依赖，仅从本地文件加载数据

功能：
1. 历史K线：从本地 CSV 加载（文件不存在返回空 DataFrame）
2. 实时行情：无外部数据源，返回空行情标记
3. 作为其他数据源的回退方案

设计原则：
- 不依赖任何第三方数据源 SDK
- **历史K线数据和实盘行情都不允许生成模拟数据**
- 无本地文件 → 返回空数据，不造假
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.data.local_data.data_loader import BuiltinDataLoader
from src.core.utils.logger import logger


class BuiltinDataSource(BaseDataSource):
    """内置数据源适配器 - 仅从本地文件加载，不模拟任何数据"""

    def __init__(self):
        """初始化内置数据源"""
        self.loader = BuiltinDataLoader()
        logger.info("内置数据源已初始化（不生成任何模拟数据）")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        获取历史K线数据

        仅从本地 CSV 文件加载，文件不存在则返回空 DataFrame。
        历史K线数据任何时候都不允许生成模拟数据。

        流程：
        1. 从本地 CSV 加载原始数据
        2. 按时间范围和字段筛选返回
        """
        raw_df = self.loader.load_data(symbol, frequency, start_time, end_time, fields)

        if raw_df.empty:
            logger.warning(
                f"未找到本地K线数据 [{symbol}]，返回空数据。"
                "请先下载历史数据：python -m src.core.data.local_data.data_updater --task=all"
            )
            return pd.DataFrame()

        return raw_df

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """
        获取实时行情

        内置数据源无外部行情接入能力，所有品种均返回空行情标记。
        实盘行情任何时候都不允许生成模拟数据。
        """
        result = {}
        for symbol in symbols:
            result[symbol] = self._empty_quote(symbol)
        return result

    def check_health(self) -> bool:
        """健康检查（始终返回 True）"""
        return True

    def reconnect(self):
        """重新连接（无操作）"""
        logger.info("内置数据源重连中...")

    def _empty_quote(self, symbol: str) -> Dict:
        """返回空行情数据"""
        from datetime import datetime
        return {
            'symbol': symbol,
            'price': 0,
            'open': 0,
            'high': 0,
            'low': 0,
            'volume': 0,
            'timestamp': datetime.now().isoformat(),
            'error': True
        }

