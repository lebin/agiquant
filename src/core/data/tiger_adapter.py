#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tiger_adapter.py

import pandas as pd
from typing import Dict, List, Optional
from tigeropen.common.consts import Market, BarPeriod
from tigeropen.quote.quote_client import QuoteClient
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class TigerDataSource(BaseDataSource):
    """老虎证券数据源适配器（港股、美股、A股）"""

    def __init__(self, tiger_id: str, private_key: str):
        self.tiger_id = tiger_id
        self.private_key = private_key
        self.quote_client = QuoteClient(tiger_id, private_key)
        logger.info(f"老虎证券连接成功 (tiger_id={self.tiger_id})")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        period = {'1d': BarPeriod.DAY, '1h': BarPeriod.HOUR, '1m': BarPeriod.MIN}.get(frequency, BarPeriod.DAY)
        market = self._detect_market(symbol)

        bars = self.quote_client.get_bars(
            symbol=symbol,
            period=period,
            start=start_time,
            end=end_time,
            market=market
        )

        df = pd.DataFrame([{
            'datetime': bar.time,
            'open': bar.open, 'high': bar.high,
            'low': bar.low, 'close': bar.close,
            'volume': bar.volume
        } for bar in bars])

        if not df.empty:
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)
        if fields:
            df = df[[f for f in fields if f in df.columns]]
        return df

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        result = {}
        for sym in symbols:
            market = self._detect_market(sym)
            tick = self.quote_client.get_trade_tick(sym, market)
            if tick:
                result[sym] = {
                    'symbol': sym,
                    'last_price': tick[-1].price if tick else None,
                    'bid_price': tick[-1].ask_price if tick else None,
                    'ask_price': tick[-1].bid_price if tick else None,
                    'volume': tick[-1].volume if tick else None,
                    'high': tick[-1].high if tick else None,
                    'low': tick[-1].low if tick else None,
                    'open': tick[-1].open if tick else None,
                    'close': tick[-1].close if tick else None,
                    'timestamp': tick[-1].time if tick else None
                }
            else:
                result[sym] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        try:
            self.quote_client.get_trade_tick('AAPL', Market.US)
            return True
        except Exception:
            return False

    def reconnect(self):
        """重新连接"""
        pass

    def _detect_market(self, symbol: str) -> Market:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return Market.US
            elif exchange.upper() == 'HK':
                return Market.HK
            elif exchange.upper() in ['SH', 'SZ']:
                return Market.CN
        return Market.US