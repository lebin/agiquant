#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/myquant_adapter.py

import pandas as pd
from typing import Dict, List, Optional
import myquant as mq
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class MyQuantDataSource(BaseDataSource):
    """MyQuant 数据源适配器（股票/基金）"""

    def __init__(self, username: str, password: str, account_id: str):
        self.username = username
        self.password = password
        self.account_id = account_id
        self._connect()

    def _connect(self):
        mq.login(self.username, self.password)
        logger.info(f"MyQuant 连接成功 (account={self.account_id})")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        df = mq.get_history(symbol, frequency, start_time, end_time)
        if fields:
            df = df[fields]
        return df

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        tick_data = mq.get_quote(symbols)
        result = {}
        for sym in symbols:
            if sym in tick_data:
                data = tick_data[sym]
                result[sym] = {
                    'symbol': sym,
                    'last_price': data.get('last_price', 0),
                    'bid_price': data.get('bid_price', 0),
                    'ask_price': data.get('ask_price', 0),
                    'volume': data.get('volume', 0),
                    'high': data.get('high', 0),
                    'low': data.get('low', 0),
                    'open': data.get('open', 0),
                    'close': data.get('close', 0),
                    'timestamp': data.get('time', '')
                }
            else:
                result[sym] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        try:
            _ = mq.get_quote(['000001.SZ'])
            return True
        except Exception:
            return False

    def reconnect(self):
        """重新连接"""
        logger.info("MyQuant 主动重连中...")
        try:
            mq.logout()
        except Exception:
            pass
        self._connect()