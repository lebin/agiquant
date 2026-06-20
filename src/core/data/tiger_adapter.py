#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tiger_adapter.py

"""
老虎证券数据源适配器（港股/美股/A股）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 tigeropen ====================
try:
    from tigeropen.common.consts import Market, BarPeriod
    from tigeropen.quote.quote_client import QuoteClient
    _TIGER_AVAILABLE = True
except ImportError:
    Market = None
    BarPeriod = None
    QuoteClient = None
    _TIGER_AVAILABLE = False
    logger.debug("tigeropen 不可用，请安装: pip install tigeropen")


class TigerDataSource(BaseDataSource):
    """老虎证券数据源适配器"""

    def __init__(self, tiger_id: str, private_key: str):
        self.tiger_id = tiger_id
        self.private_key = private_key
        self._client = None
        self._connected = False

        if _TIGER_AVAILABLE:
            self._connect()
        else:
            logger.warning("tigeropen 不可用，请安装: pip install tigeropen")

    def _connect(self):
        """连接老虎证券"""
        if not _TIGER_AVAILABLE:
            return

        try:
            self._client = QuoteClient(self.tiger_id, self.private_key)
            self._connected = True
            logger.info(f"老虎证券连接成功 (tiger_id={self.tiger_id})")
        except Exception as e:
            logger.error(f"老虎证券连接失败: {e}")
            self._connected = False

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        try:
            period = {'1d': BarPeriod.DAY, '1h': BarPeriod.HOUR, '1m': BarPeriod.MIN}.get(frequency, BarPeriod.DAY)
            market = self._detect_market(symbol)

            bars = self._client.get_bars(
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

        except Exception as e:
            logger.error(f"老虎证券获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {sym: None for sym in symbols}

        result = {}
        for sym in symbols:
            try:
                market = self._detect_market(sym)
                tick = self._client.get_trade_tick(sym, market)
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
            except Exception as e:
                logger.error(f"老虎证券获取行情失败 {sym}: {e}")
                result[sym] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("老虎证券主动重连中...")
        self._connected = False
        self._connect()

    def _detect_market(self, symbol: str) -> 'Market':
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return Market.US
            elif exchange.upper() == 'HK':
                return Market.HK
            elif exchange.upper() in ['SH', 'SZ']:
                return Market.CN
        return Market.US