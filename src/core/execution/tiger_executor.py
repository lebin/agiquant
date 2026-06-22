#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/tiger_executor.py

"""
老虎证券交易执行器（港股/美股/A股）

功能：
1. 下单
2. 撤单
3. 获取持仓

依赖：
    tigeropen>=3.5.9

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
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

    def __init__(self, tiger_id: str = None, private_key: str = None, account: str = None):
        """
        初始化老虎执行器

        Args:
            tiger_id: 老虎证券 ID
            private_key: RSA 私钥
            account: 账户ID
        """
        self.tiger_id = tiger_id
        self.private_key = private_key
        self.account = account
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
            self._client = TradeClient(self.tiger_id, self.private_key)
            self._connected = True
            logger.info(f"老虎证券交易连接成功 (account={self.account})")
        except Exception as e:
            self._connected = False
            logger.error(f"老虎证券交易连接失败: {e}")
            raise RuntimeError(f"老虎证券连接失败: {e}")

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        self._ensure_connected()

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
        self._ensure_connected()

        try:
            return self._client.cancel_order(order_id)
        except Exception as e:
            logger.error(f"老虎证券撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        self._ensure_connected()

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
        self._ensure_connected()