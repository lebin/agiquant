#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Tushare 数据源适配器
"""

import pandas as pd
from typing import Dict, List, Optional
import tushare as ts
from core.data.base_data_source import BaseDataSource
from core.utils.logger import logger

class TushareDataSource(BaseDataSource):
    """Tushare 数据源适配器"""
    
    def __init__(self, token: str):
        self.pro = ts.pro_api(token)
        logger.info(f"Tushare 连接成功 (token={token[:8]}...)")
        
    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        if '.' in symbol:
            code, exchange = symbol.split('.')
            ts_code = f"{code}.{exchange}"
        else:
            ts_code = symbol
            
        if self._is_stock(symbol):
            df = self.pro.daily(ts_code=ts_code, start_date=start_time, end_date=end_time)
        elif self._is_futures(symbol):
            df = self.pro.futures_daily(ts_code=ts_code, start_date=start_time, end_date=end_time)
        else:
            raise ValueError(f"不支持的品种: {symbol}")
            
        df.rename(columns={
            'trade_date': 'datetime',
            'open': 'open', 'high': 'high', 'low': 'low',
            'close': 'close', 'vol': 'volume'
        }, inplace=True)
        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)
        
        if fields:
            df = df[[f for f in fields if f in df.columns]]
        return df
        
    def get_full_tick(self, symbols: List[str]) -> Dict:
        """实时行情（需 Pro 版）"""
        return {}
        
    def check_health(self) -> bool:
        """健康检查"""
        try:
            self.pro.daily(ts_code='000001.SZ', start_date='20240101', end_date='20240101')
            return True
        except Exception:
            return False
            
    def reconnect(self):
        """重新连接"""
        logger.info("Tushare 主动重连中...")
        pass
        
    def _is_stock(self, symbol: str) -> bool:
        return '.' in symbol and symbol.split('.')[1] in ['SH', 'SZ']
        
    def _is_futures(self, symbol: str) -> bool:
        return '.' in symbol and symbol.split('.')[1] in ['SHFE', 'DCE', 'CZCE', 'CFFEX']