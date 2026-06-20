#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/tiger_executor.py

"""
老虎证券交易执行器（港股/美股/A股）
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 tigeropen ====================
try:
    from tigeropen.trade.trade_client import TradeClient
    from tigeropen.common.consts import OrderSide, TimeInForce, OrderType as TigerOrderType
    _TIGER_AVAILABLE = True
except ImportError:
    TradeClient = None
    OrderSide = None
    TimeInForce = None
    TigerOrderType = None
    _TIGER_AVAILABLE = False
    logger.debug("tigeropen 不可用，请安装: pip install tigeropen")


class TigerExecutor(BaseExecutor):
    """老虎证券交易执行器"""

    def __init__(self, tiger_id: str, private_key: str, account: str):
        self.tiger_id = tiger_id
        self.private_key = private_key
        self.account = account
        self._client = None
        self._connected = False

        if _TIGER_AVAILABLE:
            self._connect()
        else:
            logger.warning("tigeropen 不可用，请安装: pip install tigeropen")

    def _connect(self):
        """连接老虎证券"""
        if not _TIGER_AVAILABLE:
            return

        try:
            self._client = TradeClient(self.tiger_id, self.private_key)
            self._connected = True
            logger.info(f"老虎证券交易连接成功 (account={self.account})")
        except Exception as e:
            logger.error(f"老虎证券交易连接失败: {e}")
            self._connected = False

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': '老虎证券未连接'}

        try:
            side = OrderSide.BUY
            order_type_enum = TigerOrderType.LMT if order_type == 'limit' else TigerOrderType.MKT

            order = self._client.place_order(
                account=self.account,
                symbol=stock_code,
                side=side,
                order_type=order_type_enum,
                quantity=order_volume,
                limit_price=price,
                time_in_force=TimeInForce.DAY
            )
            return {
                'order_id': order.order_id,
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }
        except Exception as e:
            logger.error(f"老虎证券下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return False

        try:
            return self._client.cancel_order(order_id)
        except Exception as e:
            logger.error(f"老虎证券撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        try:
            positions = self._client.get_positions(account=self.account)
            return pd.DataFrame([{
                'symbol': pos.symbol,
                'quantity': pos.quantity,
                'avg_price': pos.avg_price,
                'market_price': pos.market_price,
                'unrealized_pnl': pos.unrealized_pnl
            } for pos in positions])
        except Exception as e:
            logger.error(f"老虎证券获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("老虎证券主动重连中...")
        self._connected = False
        self._connect()