#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/xtquant_adapter.py

"""
miniQMT 数据源适配器（股票/基金/指数/期权）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 xtquant ====================
try:
    from xtquant import xtdata
    _XTQUANT_AVAILABLE = True
except ImportError:
    xtdata = None
    _XTQUANT_AVAILABLE = False
    logger.debug("xtquant 不可用，请安装: pip install xtquant")


class XtQuantDataSource(BaseDataSource):
    """miniQMT 数据源适配器"""

    def __init__(self, account_id: str):
        self.account_id = account_id
        self._connected = False

        if _XTQUANT_AVAILABLE:
            self._connect()
        else:
            logger.warning("xtquant 不可用，请安装: pip install xtquant")

    def _connect(self):
        """连接 miniQMT"""
        if not _XTQUANT_AVAILABLE:
            return

        try:
            xtdata.init()
            xtdata.enable_hello()
            self._connected = True
            logger.info(f"miniQMT 连接成功 (account={self.account_id})")
        except Exception as e:
            logger.error(f"miniQMT 连接失败: {e}")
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
            start = pd.to_datetime(start_time).strftime('%Y%m%d') if start_time else None
            end = pd.to_datetime(end_time).strftime('%Y%m%d') if end_time else None
            period = {'1d': '1d', '1h': '1h', '1m': '1m', 'tick': 'tick'}.get(frequency, '1d')

            data = xtdata.get_market_data_ex(
                stock_list=[symbol],
                period=period,
                start_time=start,
                end_time=end,
                count=-1
            )
            if not data or symbol not in data:
                return pd.DataFrame()

            df = data[symbol]
            df.rename(columns={
                'open': 'open', 'high': 'high', 'low': 'low',
                'close': 'close', 'volume': 'volume'
            }, inplace=True)
            df.index = pd.to_datetime(df.index)

            if fields:
                df = df[[f for f in fields if f in df.columns]]
            return df

        except Exception as e:
            logger.error(f"miniQMT 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {sym: None for sym in symbols}

        try:
            data = xtdata.get_full_tick(symbols)
            result = {}
            for symbol in symbols:
                if symbol in data:
                    q = data[symbol]
                    result[symbol] = {
                        'symbol': symbol,
                        'last_price': q['close'],
                        'bid_price': q['bid1'],
                        'ask_price': q['ask1'],
                        'volume': q['volume'],
                        'high': q['high'],
                        'low': q['low'],
                        'open': q['open'],
                        'close': q['close'],
                        'timestamp': q['time']
                    }
                else:
                    result[symbol] = None
            return result
        except Exception as e:
            logger.error(f"miniQMT 获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("miniQMT 主动重连中...")
        self._connected = False
        if _XTQUANT_AVAILABLE:
            try:
                xtdata.close()
            except Exception:
                pass
        self._connect()