#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tiger_adapter.py

"""
老虎证券数据源适配器（港股/美股/A股）

功能：
1. 获取历史 K 线数据
2. 获取实时行情
3. 健康检查与重连

依赖：
    tigeropen>=3.5.9

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 tigeropen ====================
try:
    from tigeropen.common.consts import Market, BarPeriod
    from tigeropen.quote.quote_client import QuoteClient
    _TIGER_AVAILABLE = True
except ImportError:
    Market = None
    BarPeriod = None
    QuoteClient = None
    _TIGER_AVAILABLE = False
    logger.debug("tigeropen 不可用，请安装: pip install tigeropen")


class TigerDataSource(BaseDataSource):
    """老虎证券数据源适配器"""

    def __init__(self, tiger_id: str = None, private_key: str = None):
        """
        初始化老虎数据源

        Args:
            tiger_id: 老虎证券 ID
            private_key: RSA 私钥
        """
        self.tiger_id = tiger_id
        self.private_key = private_key
        self._client = None
        self._connected = False

        if not self.tiger_id or not self.private_key:
            from src.config.settings import settings
            self.tiger_id = getattr(settings, 'TIGER_ID', '')
            self.private_key = getattr(settings, 'TIGER_PRIVATE_KEY', '')

        if not _TIGER_AVAILABLE:
            logger.warning("tigeropen 不可用，请安装: pip install tigeropen")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _TIGER_AVAILABLE:
            raise RuntimeError("tigeropen 未安装，请执行: pip install tigeropen")

        if not self.tiger_id or not self.private_key:
            raise ValueError("老虎证券 ID 或私钥未设置")

        try:
            self._client = QuoteClient(self.tiger_id, self.private_key)
            self._connected = True
            logger.info(f"老虎证券连接成功 (tiger_id={self.tiger_id})")
        except Exception as e:
            self._connected = False
            logger.error(f"老虎证券连接失败: {e}")
            raise RuntimeError(f"老虎证券连接失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            # 周期映射
            period_map = {'1d': BarPeriod.DAY, '1h': BarPeriod.HOUR, '1m': BarPeriod.MIN}
            period = period_map.get(frequency, BarPeriod.DAY)

            market = self._detect_market(symbol)

            bars = self._client.get_bars(
                symbol=symbol,
                period=period,
                start=start_time,
                end=end_time,
                market=market
            )

            df = pd.DataFrame([{
                'datetime': bar.time,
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
            logger.error(f"老虎证券获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        self._ensure_connected()

        try:
            result = {}
            for sym in symbols:
                market = self._detect_market(sym)
                tick = self._client.get_trade_tick(sym, market)

                if tick:
                    result[sym] = {
                        'symbol': sym,
                        'last_price': tick[-1].price if tick else 0,
                        'bid_price': tick[-1].ask_price if tick else 0,
                        'ask_price': tick[-1].bid_price if tick else 0,
                        'volume': tick[-1].volume if tick else 0,
                        'high': tick[-1].high if tick else 0,
                        'low': tick[-1].low if tick else 0,
                        'open': tick[-1].open if tick else 0,
                        'close': tick[-1].close if tick else 0,
                        'timestamp': tick[-1].time if tick else '',
                        'error': False
                    }
                else:
                    result[sym] = None

            return result

        except Exception as e:
            logger.error(f"老虎证券获取行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("老虎证券主动重连中...")
        self._connected = False
        self._ensure_connected()

    def _detect_market(self, symbol: str):
        """检测市场类型"""
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return Market.US
            elif exchange.upper() == 'HK':
                return Market.HK
            elif exchange.upper() in ['SH', 'SZ']:
                return Market.CN
        return Market.US