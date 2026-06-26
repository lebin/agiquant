#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/futu_adapter.py

"""
富途证券数据源适配器（港股/美股/A股）

功能：
1. 获取历史 K 线数据
2. 获取实时行情
3. 健康检查与重连

依赖：
    futu-api>=10.7.6708

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 futu ====================
try:
    from futu import OpenQuoteContext, KLType
    _FUTU_AVAILABLE = True
except ImportError:
    OpenQuoteContext = None
    KLType = None
    _FUTU_AVAILABLE = False
    logger.debug("futu-api 不可用，请安装: pip install futu-api")


class FutuDataSource(BaseDataSource):
    """富途证券数据源适配器"""

    def __init__(self, host: str = '127.0.0.1', port: int = 11111):
        """
        初始化富途数据源

        Args:
            host: 富途牛牛客户端地址
            port: 富途牛牛客户端端口
        """
        self.host = host
        self.port = port
        self._quote_ctx = None
        self._connected = False

        if not _FUTU_AVAILABLE:
            logger.warning("futu-api 不可用，请安装: pip install futu-api")

    def _ensure_connected(self):
        """确保已连接（懒加载初始化）"""
        if self._connected:
            return

        if not _FUTU_AVAILABLE:
            raise RuntimeError("futu-api 未安装，请执行: pip install futu-api")

        try:
            self._quote_ctx = OpenQuoteContext(self.host, self.port)
            self._quote_ctx.start()
            self._connected = True
            logger.info(f"富途数据连接成功 (host={self.host}:{self.port})")
        except Exception as e:
            self._connected = False
            logger.error(f"富途数据连接失败: {e}")
            raise RuntimeError(f"富途连接失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            futu_symbol = self._to_futu_code(symbol)

            # K线类型映射
            kl_type_map = {'1d': KLType.K_DAY, '1h': KLType.K_60M, '1m': KLType.K_1M}
            kl_type = kl_type_map.get(frequency, KLType.K_DAY)

            ret, data = self._quote_ctx.request_history_kline(
                code=futu_symbol,
                start=start_time,
                end=end_time,
                kl_type=kl_type
            )

            if ret != 0:
                logger.error(f"富途历史数据获取失败: {data}")
                return pd.DataFrame()

            df = data.to_pd()
            df.rename(columns={
                'time': 'datetime',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            }, inplace=True)

            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.error(f"富途获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        self._ensure_connected()

        try:
            futu_symbols = [self._to_futu_code(sym) for sym in symbols]
            ret, data = self._quote_ctx.get_market_snapshot(futu_symbols)

            if ret != 0:
                return {sym: None for sym in symbols}

            result = {}
            for row in data.to_pd().itertuples():
                sym = row.code
                result[sym] = {
                    'symbol': sym,
                    'last_price': row.last_price,
                    'bid_price': row.bid_price,
                    'ask_price': row.ask_price,
                    'volume': row.volume,
                    'high': row.high_price,
                    'low': row.low_price,
                    'open': row.open_price,
                    'close': row.close_price,
                    'timestamp': row.timestamp,
                    'error': False
                }

            return result

        except Exception as e:
            logger.error(f"富途获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("富途主动重连中...")
        self._connected = False
        if self._quote_ctx:
            try:
                self._quote_ctx.close()
            except Exception:
                pass
        self._ensure_connected()

    def _to_futu_code(self, symbol: str) -> str:
        """转换为富途代码格式"""
        if '.' in symbol:
            code, exchange = symbol.split('.')
            code = FutuDataSource.strip_internal_prefix(code)
            if exchange.upper() == 'US':
                return f"US.{code}"
            elif exchange.upper() == 'HK':
                return f"HK.{code}"
            elif exchange.upper() == 'SH':
                return f"SH.{code}"
            elif exchange.upper() == 'SZ':
                return f"SZ.{code}"
        else:
            code = FutuDataSource.strip_internal_prefix(symbol)
            return code
        return symbol