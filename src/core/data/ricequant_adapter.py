#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ricequant_adapter.py

"""
RiceQuant 数据源适配器
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 rqdatac ====================
try:
    import rqdatac
    _RQDATA_AVAILABLE = True
except ImportError:
    rqdatac = None
    _RQDATA_AVAILABLE = False
    logger.debug("rqdatac 不可用，请安装: pip install rqdatac")


class RiceQuantDataSource(BaseDataSource):
    """RiceQuant 数据源适配器"""

    def __init__(self, license_path: str):
        self.license_path = license_path
        self._connected = False

        if _RQDATA_AVAILABLE:
            self._connect()
        else:
            logger.warning("rqdatac 不可用，请安装: pip install rqdatac")

    def _connect(self):
        """连接 RiceQuant"""
        if not _RQDATA_AVAILABLE:
            return

        try:
            rqdatac.init(license_path=self.license_path)
            self._connected = True
            logger.info(f"RiceQuant 连接成功 (license={self.license_path})")
        except Exception as e:
            logger.error(f"RiceQuant 连接失败: {e}")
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
            rq_symbol = self._to_rq_code(symbol)
            df = rqdatac.get_price(
                rq_symbol,
                start_date=start_time,
                end_date=end_time,
                frequency=frequency,
                fields=fields or ['open', 'high', 'low', 'close', 'volume']
            )
            return df
        except Exception as e:
            logger.error(f"RiceQuant 获取历史数据失败: {e}")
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
                rq_symbol = self._to_rq_code(sym)
                tick = rqdatac.get_tick(rq_symbol)
                if tick is not None:
                    result[sym] = {
                        'symbol': sym,
                        'last_price': tick['last_price'],
                        'bid_price': tick['bid1'],
                        'ask_price': tick['ask1'],
                        'volume': tick['volume'],
                        'high': tick['high'],
                        'low': tick['low'],
                        'open': tick['open'],
                        'close': tick['close'],
                        'timestamp': tick['time']
                    }
                else:
                    result[sym] = None
            except Exception as e:
                logger.error(f"RiceQuant 获取实时行情失败 {sym}: {e}")
                result[sym] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("RiceQuant 主动重连中...")
        self._connected = False
        self._connect()

    def _to_rq_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'SZ':
                return f"{code}.XSHE"
            elif exchange.upper() == 'SH':
                return f"{code}.XSHG"
        return symbol