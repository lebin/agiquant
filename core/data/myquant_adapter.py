#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
MyQuant 数据源适配器（股票/基金）
"""

import pandas as pd
from typing import Dict, List, Optional
import myquant as mq
from core.data.base_data_source import BaseDataSource
from core.utils.logger import logger

class MyQuantDataSource(BaseDataSource):
    """MyQuant 数据源适配器"""
    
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
                    'last_price': data['last_price'],
                    'bid_price': data['bid_price'],
                    'ask_price': data['ask_price'],
                    'volume': data['volume'],
                    'high': data['high'],
                    'low': data['low'],
                    'open': data['open'],
                    'close': data['close'],
                    'timestamp': data['time']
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