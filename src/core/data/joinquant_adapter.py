#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/joinquant_adapter.py

import pandas as pd
from typing import Dict, List, Optional
import jqdata
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class JoinQuantDataSource(BaseDataSource):
    """JoinQuant 数据源适配器（主要回测用）"""

    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self._init_jq()

    def _init_jq(self):
        jqdata.auth(self.username, self.password)
        logger.info(f"JoinQuant 连接成功 (user={self.username})")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        jq_symbol = self._to_jq_code(symbol)
        df = jqdata.get_price(
            security=jq_symbol,
            start_date=start_time,
            end_date=end_time,
            frequency=frequency,
            fields=fields or ['open', 'high', 'low', 'close', 'volume']
        )
        return df

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """JoinQuant 不支持实时行情"""
        return {}

    def check_health(self) -> bool:
        """健康检查"""
        try:
            jqdata.get_price('000001.XSHE', start_date='20240101', end_date='20240101')
            return True
        except Exception:
            return False

    def reconnect(self):
        """重新连接"""
        pass

    def _to_jq_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'SZ':
                return f"{code}.XSHE"
            elif exchange.upper() == 'SH':
                return f"{code}.XSHG"
        return symbol