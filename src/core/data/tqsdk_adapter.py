#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tqsdk_adapter.py

"""
TqSdk 数据源适配器（期货）
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.symbol_manager import SymbolManager
from src.core.utils.logger import logger

# ==================== 安全导入 TqSdk ====================
try:
    from tqsdk import TqApi, TqAuth, TqSim, TqAccount
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = None
    TqAuth = None
    TqSim = None
    TqAccount = None
    _TQSDK_AVAILABLE = False
    logger.debug("TqSdk 不可用，请安装: pip install tqsdk")


class TqSdkDataSource(BaseDataSource):
    """TqSdk 数据源适配器（期货）"""

    def __init__(self, username: str, password: str,
                 account_id: Optional[str] = None, sim_mode: bool = True):
        self.username = username
        self.password = password
        self.account_id = account_id
        self.sim_mode = sim_mode
        self.symbol_manager = SymbolManager()
        self._api = None
        self._connected = False

        if _TQSDK_AVAILABLE:
            self._connect()
        else:
            logger.warning("TqSdk 不可用，请安装: pip install tqsdk")

    def _connect(self):
        """建立连接"""
        if not _TQSDK_AVAILABLE:
            logger.warning("TqSdk 不可用，跳过连接")
            return

        try:
            auth = TqAuth(self.username, self.password)
            if self.sim_mode:
                self._api = TqApi(TqSim(), auth=auth)
            else:
                if not self.account_id:
                    raise ValueError("实盘模式必须提供 account_id")
                self._api = TqApi(TqAccount(self.account_id), auth=auth)
            self._connected = True
            logger.info(f"TqSdk 连接成功 (sim_mode={self.sim_mode})")
        except Exception as e:
            logger.error(f"TqSdk 连接失败: {e}")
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
            tqsdk_symbol = self.symbol_manager.to_tqsdk(symbol)
            freq_map = {'1d': 86400, '1h': 3600, '1m': 60}
            duration = freq_map.get(frequency, 86400)

            if duration > 0:
                klines = self._api.get_kline(
                    tqsdk_symbol,
                    duration_seconds=duration,
                    start_date=start_time,
                    end_date=end_time
                )
                df = klines.to_df()
            else:
                ticks = self._api.get_tick(tqsdk_symbol)
                df = ticks.to_df()

            if df.empty:
                return pd.DataFrame()

            df.rename(columns={
                'open': 'open', 'high': 'high', 'low': 'low',
                'close': 'close', 'volume': 'volume'
            }, inplace=True)
            df.index = pd.to_datetime(df.index)

            if fields:
                df = df[[f for f in fields if f in df.columns]]
            return df

        except Exception as e:
            logger.error(f"TqSdk 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {sym: None for sym in symbols}

        result = {}
        for symbol in symbols:
            try:
                tqsdk_symbol = self.symbol_manager.to_tqsdk(symbol)
                quote = self._api.get_quote(tqsdk_symbol)
                result[symbol] = {
                    'symbol': symbol,
                    'last_price': quote.last_price,
                    'bid_price': quote.bid_price,
                    'ask_price': quote.ask_price,
                    'volume': quote.volume,
                    'high': quote.high,
                    'low': quote.low,
                    'open': quote.open,
                    'close': quote.close,
                    'timestamp': quote.datetime.isoformat()
                }
            except Exception as e:
                logger.error(f"TqSdk 获取行情失败 {symbol}: {e}")
                result[symbol] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("TqSdk 主动重连中...")
        self._connected = False
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
        self._connect()