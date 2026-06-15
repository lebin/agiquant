#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
老虎证券交易执行器（港股/美股/A股）
"""

from typing import Dict, Optional
import pandas as pd
from tigeropen.trade.trade_client import TradeClient
from tigeropen.common.consts import OrderSide, TimeInForce, OrderType as TigerOrderType
from core.execution.base_executor import BaseExecutor
from core.utils.logger import logger

class TigerExecutor(BaseExecutor):
    """老虎证券交易执行器"""
    
    def __init__(self, tiger_id: str, private_key: str, account: str):
        self.trade_client = TradeClient(tiger_id, private_key)
        self.account = account
        logger.info(f"老虎证券交易连接成功 (account={account})")
        
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        side = OrderSide.BUY  # 实际需根据策略传入
        order_type_enum = TigerOrderType.LMT if order_type == 'limit' else TigerOrderType.MKT
        
        order = self.trade_client.place_order(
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
        
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        return self.trade_client.cancel_order(order_id)
        
    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        positions = self.trade_client.get_positions(account=self.account)
        return pd.DataFrame([{
            'symbol': pos.symbol,
            'quantity': pos.quantity,
            'avg_price': pos.avg_price,
            'market_price': pos.market_price,
            'unrealized_pnl': pos.unrealized_pnl
        } for pos in positions])