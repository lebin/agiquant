#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/myquant_adapter.py

"""
MyQuant 数据源适配器（股票/基金）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 myquant ====================
try:
    import myquant as mq
    _MYQUANT_AVAILABLE = True
except ImportError:
    mq = None
    _MYQUANT_AVAILABLE = False
    logger.debug("myquant 不可用，请安装: pip install myquant")


class MyQuantDataSource(BaseDataSource):
    """MyQuant 数据源适配器"""

    def __init__(self, username: str, password: str, account_id: str):
        self.username = username
        self.password = password
        self.account_id = account_id
        self._connected = False

        if _MYQUANT_AVAILABLE:
            self._connect()
        else:
            logger.warning("myquant 不可用，请安装: pip install myquant")

    def _connect(self):
        """连接 MyQuant"""
        if not _MYQUANT_AVAILABLE:
            return

        try:
            mq.login(self.username, self.password)
            self._connected = True
            logger.info(f"MyQuant 连接成功 (account={self.account_id})")
        except Exception as e:
            logger.error(f"MyQuant 连接失败: {e}")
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
            df = mq.get_history(symbol, frequency, start_time, end_time)
            if fields:
                df = df[fields]
            return df
        except Exception as e:
            logger.error(f"MyQuant 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {sym: None for sym in symbols}

        try:
            tick_data = mq.get_quote(symbols)
            result = {}
            for sym in symbols:
                if sym in tick_data:
                    data = tick_data[sym]
                    result[sym] = {
                        'symbol': sym,
                        'last_price': data.get('last_price', 0),
                        'bid_price': data.get('bid_price', 0),
                        'ask_price': data.get('ask_price', 0),
                        'volume': data.get('volume', 0),
                        'high': data.get('high', 0),
                        'low': data.get('low', 0),
                        'open': data.get('open', 0),
                        'close': data.get('close', 0),
                        'timestamp': data.get('time', '')
                    }
                else:
                    result[sym] = None
            return result
        except Exception as e:
            logger.error(f"MyQuant 获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("MyQuant 主动重连中...")
        self._connected = False
        if _MYQUANT_AVAILABLE:
            try:
                mq.logout()
            except Exception:
                pass
        self._connect()