#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/futu_executor.py

"""
富途证券交易执行器（港股/美股/A股）
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 futu ====================
try:
    from futu import OpenSecTradeContext, TrdMarket, OrderSide, OrderType, TimeInForce
    _FUTU_AVAILABLE = True
except ImportError:
    OpenSecTradeContext = None
    TrdMarket = None
    OrderSide = None
    OrderType = None
    TimeInForce = None
    _FUTU_AVAILABLE = False
    logger.debug("futu-api 不可用，请安装: pip install futu-api")


class FutuExecutor(BaseExecutor):
    """富途证券交易执行器"""

    def __init__(self, host: str = '127.0.0.1', port: int = 11111, trd_market: str = 'HK'):
        self.host = host
        self.port = port
        self.trd_market = TrdMarket(trd_market) if _FUTU_AVAILABLE else None
        self._trade_ctx = None
        self._connected = False

        if _FUTU_AVAILABLE:
            self._connect()
        else:
            logger.warning("futu-api 不可用，请安装: pip install futu-api")

    def _connect(self):
        """连接富途证券"""
        if not _FUTU_AVAILABLE:
            return

        try:
            self._trade_ctx = OpenSecTradeContext(self.host, self.port)
            self._connected = True
            logger.info(f"富途交易连接成功 (host={self.host}:{self.port})")
        except Exception as e:
            logger.error(f"富途交易连接失败: {e}")
            self._connected = False

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': '富途未连接'}

        try:
            futu_symbol = self._to_futu_code(stock_code)
            side = OrderSide.BUY
            order_type_enum = OrderType.NORMAL if order_type == 'limit' else OrderType.MARKET

            ret, data = self._trade_ctx.place_order(
                code=futu_symbol,
                trd_market=self.trd_market,
                price=price,
                qty=order_volume,
                side=side,
                order_type=order_type_enum,
                time_in_force=TimeInForce.DAY
            )
            if ret != 0:
                logger.error(f"富途下单失败: {data}")
                return {'status': 'failed', 'error': data}

            return {
                'order_id': data.order_id,
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }
        except Exception as e:
            logger.error(f"富途下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return False

        try:
            ret, data = self._trade_ctx.modify_order(order_id=order_id, modify_type='cancel')
            return ret == 0
        except Exception as e:
            logger.error(f"富途撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        try:
            ret, data = self._trade_ctx.position_list_query()
            if ret != 0:
                return pd.DataFrame()
            return data.to_pd()
        except Exception as e:
            logger.error(f"富途获取持仓失败: {e}")
            return pd.DataFrame()

    def _to_futu_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return f"US.{code}"
            elif exchange.upper() == 'HK':
                return f"HK.{code}"
            elif exchange.upper() == 'SH':
                return f"SH.{code}"
            elif exchange.upper() == 'SZ':
                return f"SZ.{code}"
        return symbol

    def reconnect(self):
        """重新连接"""
        logger.info("富途主动重连中...")
        self._connected = False
        self._connect()