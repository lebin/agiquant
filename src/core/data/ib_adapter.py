#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ib_adapter.py

"""
盈透证券数据源适配器

功能：
1. 获取历史 K 线数据
2. 获取实时行情
3. 健康检查与重连

依赖：
    ib_insync>=0.9.86

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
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
        """
        初始化盈透数据源

        Args:
            host: IB TWS/Gateway 地址
            port: IB TWS/Gateway 端口（TWS: 7497, Gateway: 4001）
            client_id: 客户端ID
        """
        self.host = host
        self.port = port
        self.client_id = client_id
        self._ib = None
        self._connected = False

        if not _IB_AVAILABLE:
            logger.warning("ib_insync 不可用，请安装: pip install ib_insync")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _IB_AVAILABLE:
            raise RuntimeError("ib_insync 未安装，请执行: pip install ib_insync")

        try:
            self._ib = ib.IB()
            self._ib.connect(self.host, self.port, clientId=self.client_id)
            self._connected = True
            logger.info(f"盈透数据连接成功 (host={self.host}:{self.port})")
        except Exception as e:
            self._connected = False
            logger.error(f"盈透连接失败: {e}")
            raise RuntimeError(f"盈透连接失败: {e}")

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
        self._ensure_connected()

        try:
            contract = self._get_contract(symbol)

            # 周期映射
            bar_size_map = {'1d': '1 day', '1h': '1 hour', '1m': '1 min'}
            bar_size = bar_size_map.get(frequency, '1 day')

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
                'open': bar.open,
                'high': bar.high,
                'low': bar.low,
                'close': bar.close,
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
        self._ensure_connected()

        try:
            result = {}
            for sym in symbols:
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
                        'timestamp': datetime.now().isoformat(),
                        'error': False
                    }
                else:
                    result[sym] = None

            return result

        except Exception as e:
            logger.error(f"盈透获取行情失败 {sym}: {e}")
            return {sym: None for sym in symbols}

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
        self._ensure_connected()