#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/myquant_adapter.py

"""
MyQuant (掘金量化 gm) 数据源适配器（股票/基金/期货/期权）
认证方式: token
支持市场: 股票、基金、期货、期权
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 gm (掘金量化) ====================
try:
    import gm
    _MYQUANT_AVAILABLE = True
except ImportError:
    gm = None
    _MYQUANT_AVAILABLE = False
    logger.debug("gm (掘金量化) 不可用，请安装: pip install gm")


class MyQuantDataSource(BaseDataSource):
    """MyQuant (掘金量化) 数据源适配器"""

    def __init__(self, token: str):
        """
        初始化掘金量化数据源
        
        Args:
            token: 掘金量化 API Token
        """
        self.token = token
        self._connected = False

        if _MYQUANT_AVAILABLE:
            self._connect()
        else:
            logger.warning("gm (掘金量化) 不可用，请安装: pip install gm")

    def _connect(self):
        """连接掘金量化（使用 token 认证）"""
        if not _MYQUANT_AVAILABLE:
            return

        try:
            gm.set_token(self.token)
            self._connected = True
            logger.info(f"掘金量化连接成功 (token={self.token[:8]}...)")
        except Exception as e:
            logger.error(f"掘金量化连接失败: {e}")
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
            freq_map = {
                '1m': '1min',
                '5m': '5min',
                '15m': '15min',
                '30m': '30min',
                '1h': '60min',
                '1d': '1d',
                '1w': '1w',
                '1M': '1M'
            }
            freq = freq_map.get(frequency, '1d')
            
            df = gm.get_history(
                symbol=symbol,
                frequency=freq,
                start_time=start_time,
                end_time=end_time
            )
            
            if df.empty:
                return pd.DataFrame()

            df.rename(columns={
                'open': 'open', 'high': 'high', 'low': 'low',
                'close': 'close', 'volume': 'volume',
                'time': 'datetime'
            }, inplace=True)
            
            if 'datetime' in df.columns:
                df['datetime'] = pd.to_datetime(df['datetime'])
                df.set_index('datetime', inplace=True)

            if fields:
                df = df[[f for f in fields if f in df.columns]]
            
            return df

        except Exception as e:
            logger.error(f"掘金量化获取历史数据失败: {e}")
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
                quote = gm.get_current_tick(symbol)
                if quote is not None:
                    result[symbol] = {
                        'symbol': symbol,
                        'last_price': quote.get('price', 0),
                        'bid_price': quote.get('bid_price', 0),
                        'ask_price': quote.get('ask_price', 0),
                        'volume': quote.get('volume', 0),
                        'high': quote.get('high', 0),
                        'low': quote.get('low', 0),
                        'open': quote.get('open', 0),
                        'close': quote.get('pre_close', 0),
                        'timestamp': quote.get('time', '')
                    }
                else:
                    result[symbol] = None
            except Exception as e:
                logger.error(f"掘金量化获取行情失败 {symbol}: {e}")
                result[symbol] = None
        return result

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("掘金量化主动重连中...")
        self._connected = False
        self._connect()