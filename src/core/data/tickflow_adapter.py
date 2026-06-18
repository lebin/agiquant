#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tickflow_adapter.py

import pandas as pd
from typing import Dict, List, Optional
from tickflow import TickFlowClient
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class TickFlowDataSource(BaseDataSource):
    """TickFlow 数据源适配器（Python SDK 版本）"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.client = TickFlowClient(api_key=api_key if api_key else None)
        self._is_free_mode = api_key is None or api_key == ""
        if self._is_free_mode:
            logger.info("TickFlow 适配器初始化（免费模式，仅支持历史 K 线查询）")
        else:
            logger.info("TickFlow 适配器初始化（完整模式，含实时行情）")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史 K 线数据（免费模式也支持）"""
        try:
            data = self.client.get_kline(
                symbol=symbol,
                period=frequency,
                start_time=start_time,
                end_time=end_time
            )
            if not data:
                return pd.DataFrame()

            df = pd.DataFrame(data)
            df.rename(columns={
                "time": "datetime",
                "open": "open",
                "high": "high",
                "low": "low",
                "close": "close",
                "volume": "volume"
            }, inplace=True)
            df["datetime"] = pd.to_datetime(df["datetime"])
            df.set_index("datetime", inplace=True)

            if fields:
                df = df[[f for f in fields if f in df.columns]]
            return df

        except Exception as e:
            logger.error(f"TickFlow 历史数据获取失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情（仅完整模式支持）"""
        if self._is_free_mode:
            logger.warning("免费模式不支持实时行情")
            return {sym: None for sym in symbols}

        result = {}
        for sym in symbols:
            try:
                tick = self.client.get_quote(symbol)
                if tick:
                    result[sym] = {
                        'symbol': sym,
                        'last_price': tick.get('last'),
                        'bid_price': tick.get('bid'),
                        'ask_price': tick.get('ask'),
                        'volume': tick.get('volume'),
                        'high': tick.get('high'),
                        'low': tick.get('low'),
                        'open': tick.get('open'),
                        'close': tick.get('close'),
                        'timestamp': tick.get('time')
                    }
                else:
                    result[sym] = None
            except Exception as e:
                logger.error(f"TickFlow 实时行情获取失败 {sym}: {e}")
                result[sym] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        try:
            self.client.get_kline(symbol="000001.SZ", period="1d", limit=1)
            return True
        except Exception:
            return False

    def reconnect(self):
        """重新连接（无操作）"""
        pass