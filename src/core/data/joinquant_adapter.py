#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/joinquant_adapter.py

"""
JoinQuant 数据源适配器（主要回测用）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 jqdata ====================
try:
    import jqdata
    _JQDATA_AVAILABLE = True
except ImportError:
    jqdata = None
    _JQDATA_AVAILABLE = False
    logger.debug("jqdata 不可用，请安装: pip install jqdata")


class JoinQuantDataSource(BaseDataSource):
    """JoinQuant 数据源适配器"""

    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self._connected = False

        if _JQDATA_AVAILABLE:
            self._connect()
        else:
            logger.warning("jqdata 不可用，请安装: pip install jqdata")

    def _connect(self):
        """连接 JoinQuant"""
        if not _JQDATA_AVAILABLE:
            return

        try:
            jqdata.auth(self.username, self.password)
            self._connected = True
            logger.info(f"JoinQuant 连接成功 (user={self.username})")
        except Exception as e:
            logger.error(f"JoinQuant 连接失败: {e}")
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
            jq_symbol = self._to_jq_code(symbol)
            df = jqdata.get_price(
                security=jq_symbol,
                start_date=start_time,
                end_date=end_time,
                frequency=frequency,
                fields=fields or ['open', 'high', 'low', 'close', 'volume']
            )
            return df
        except Exception as e:
            logger.error(f"JoinQuant 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """JoinQuant 不支持实时行情"""
        logger.warning("JoinQuant 不支持实时行情")
        return {}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("JoinQuant 主动重连中...")
        self._connected = False
        self._connect()

    def _to_jq_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'SZ':
                return f"{code}.XSHE"
            elif exchange.upper() == 'SH':
                return f"{code}.XSHG"
        return symbol