#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/ricequant_adapter.py

import pandas as pd
from typing import Dict, List, Optional
import rqdatac
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class RiceQuantDataSource(BaseDataSource):
    """RiceQuant 数据源适配器"""

    def __init__(self, license_path: str):
        self.license_path = license_path
        self._init_rq()

    def _init_rq(self):
        rqdatac.init(license_path=self.license_path)
        logger.info(f"RiceQuant 连接成功 (license={self.license_path})")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        rq_symbol = self._to_rq_code(symbol)
        df = rqdatac.get_price(
            rq_symbol,
            start_date=start_time,
            end_date=end_time,
            frequency=frequency,
            fields=fields or ['open', 'high', 'low', 'close', 'volume']
        )
        return df

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        result = {}
        for sym in symbols:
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
        return result

    def check_health(self) -> bool:
        """健康检查"""
        try:
            _ = rqdatac.get_price('000001.XSHE', start_date='20240101', end_date='20240101')
            return True
        except Exception:
            return False

    def reconnect(self):
        """重新连接"""
        pass

    def _to_rq_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'SZ':
                return f"{code}.XSHE"
            elif exchange.upper() == 'SH':
                return f"{code}.XSHG"
        return symbol