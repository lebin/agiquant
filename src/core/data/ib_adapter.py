#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ib_adapter.py

"""
盈透证券数据源适配器
"""

import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 ib_insync ====================
try:
    import ib_insync as ib
    _IB_AVAILABLE = True
except ImportError:
    ib = None
    _IB_AVAILABLE = False
    logger.debug("ib_insync 不可用，请安装: pip install ib_insync")


class IBDataSource(BaseDataSource):
    """盈透证券数据源适配器"""

    def __init__(self, host: str = '127.0.0.1', port: int = 7497, client_id: int = 1):
        self.host = host
        self.port = port
        self.client_id = client_id
        self._ib = None
        self._connected = False

        if _IB_AVAILABLE:
            self._connect()
        else:
            logger.warning("ib_insync 不可用，请安装: pip install ib_insync")

    def _connect(self):
        """连接盈透证券"""
        if not _IB_AVAILABLE:
            return

        try:
            self._ib = ib.IB()
            self._ib.connect(self.host, self.port, clientId=self.client_id)
            self._connected = True
            logger.info(f"盈透数据连接成功 (host={self.host}:{self.port})")
        except Exception as e:
            logger.error(f"盈透连接失败: {e}")
            self._connected = False

    def _get_contract(self, symbol: str):
        """获取合约对象"""
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return ib.Stock(code, 'SMART', 'USD')
            elif exchange.upper() == 'HK':
                return ib.Stock(code, 'SEHK', 'HKD')
            elif exchange.upper() in ['SH', 'SZ']:
                return ib.Stock(code, 'SMART', 'CNY')
            elif exchange.upper() in ['SHFE', 'DCE', 'CZCE', 'CFFEX']:
                return ib.Future(code, exchange)
        return ib.Stock(symbol, 'SMART', 'USD')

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
            contract = self._get_contract(symbol)
            bar_size = {'1d': '1 day', '1h': '1 hour', '1m': '1 min'}.get(frequency, '1 day')

            end = datetime.now() if end_time is None else pd.to_datetime(end_time)
            start = end - pd.Timedelta(days=30) if start_time is None else pd.to_datetime(start_time)

            bars = self._ib.reqHistoricalData(
                contract,
                endDateTime=end.strftime('%Y%m%d %H:%M:%S'),
                durationStr='30 D',
                barSizeSetting=bar_size,
                whatToShow='TRADES',
                useRTH=True,
                formatDate=1
            )

            df = pd.DataFrame([{
                'datetime': bar.date,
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
            logger.error(f"盈透获取历史数据失败: {e}")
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
                contract = self._get_contract(sym)
                ticker = self._ib.reqMktData(contract, '', False, False)
                self._ib.sleep(0.5)
                if ticker:
                    result[sym] = {
                        'symbol': sym,
                        'last_price': ticker.last,
                        'bid_price': ticker.bid,
                        'ask_price': ticker.ask,
                        'volume': ticker.volume,
                        'high': ticker.high,
                        'low': ticker.low,
                        'open': ticker.open,
                        'close': ticker.close,
                        'timestamp': datetime.now().isoformat()
                    }
                else:
                    result[sym] = None
            except Exception as e:
                logger.error(f"盈透获取行情失败 {sym}: {e}")
                result[sym] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("盈透主动重连中...")
        self._connected = False
        if self._ib:
            try:
                self._ib.disconnect()
            except Exception:
                pass
        self._connect()