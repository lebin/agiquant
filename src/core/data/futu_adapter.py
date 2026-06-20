#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/futu_adapter.py

"""
富途证券数据源适配器（港股/美股/A股）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 futu ====================
try:
    from futu import OpenQuoteContext, KLType
    _FUTU_AVAILABLE = True
except ImportError:
    OpenQuoteContext = None
    KLType = None
    _FUTU_AVAILABLE = False
    logger.debug("futu-api 不可用，请安装: pip install futu-api")


class FutuDataSource(BaseDataSource):
    """富途证券数据源适配器"""

    def __init__(self, host: str = '127.0.0.1', port: int = 11111):
        self.host = host
        self.port = port
        self._quote_ctx = None
        self._connected = False

        if _FUTU_AVAILABLE:
            self._connect()
        else:
            logger.warning("futu-api 不可用，请安装: pip install futu-api")

    def _connect(self):
        """连接富途证券"""
        if not _FUTU_AVAILABLE:
            return

        try:
            self._quote_ctx = OpenQuoteContext(self.host, self.port)
            self._quote_ctx.start()
            self._connected = True
            logger.info(f"富途数据连接成功 (host={self.host}:{self.port})")
        except Exception as e:
            logger.error(f"富途数据连接失败: {e}")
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
            futu_symbol = self._to_futu_code(symbol)
            kl_type = {'1d': KLType.K_DAY, '1h': KLType.K_60M, '1m': KLType.K_1M}.get(frequency, KLType.K_DAY)

            ret, data = self._quote_ctx.request_history_kline(
                code=futu_symbol,
                start=start_time,
                end=end_time,
                kl_type=kl_type
            )
            if ret != 0:
                logger.error(f"富途历史数据获取失败: {data}")
                return pd.DataFrame()

            df = data.to_pd()
            df.rename(columns={
                'time': 'datetime', 'open': 'open', 'high': 'high',
                'low': 'low', 'close': 'close', 'volume': 'volume'
            }, inplace=True)
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)
            if fields:
                df = df[[f for f in fields if f in df.columns]]
            return df

        except Exception as e:
            logger.error(f"富途获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {sym: None for sym in symbols}

        try:
            futu_symbols = [self._to_futu_code(sym) for sym in symbols]
            ret, data = self._quote_ctx.get_market_snapshot(futu_symbols)
            if ret != 0:
                return {sym: None for sym in symbols}

            result = {}
            for row in data.to_pd().itertuples():
                sym = row.code
                result[sym] = {
                    'symbol': sym,
                    'last_price': row.last_price,
                    'bid_price': row.bid_price,
                    'ask_price': row.ask_price,
                    'volume': row.volume,
                    'high': row.high_price,
                    'low': row.low_price,
                    'open': row.open_price,
                    'close': row.close_price,
                    'timestamp': row.timestamp
                }
            return result

        except Exception as e:
            logger.error(f"富途获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("富途主动重连中...")
        self._connected = False
        if self._quote_ctx:
            try:
                self._quote_ctx.close()
            except Exception:
                pass
        self._connect()

    def _to_futu_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return f"US.{code}"
            elif exchange.upper() == 'HK':
                return f"HK.{code}"
            elif exchange.upper() == 'SH':
                return f"SH.{code}"
            elif exchange.upper() == 'SZ':
                return f"SZ.{code}"
        return symbol