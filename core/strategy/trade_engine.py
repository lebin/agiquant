#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
交易引擎 - 核心交易执行与状态管理
"""

from datetime import datetime
from typing import Dict, Optional, List
from core.models.order import Order, OrderSide, OrderType, OrderStatus
from core.models.position import Position
from core.storage.database import Database
from core.utils.logger import logger

class TradeEngine:
    """交易引擎 - 负责订单执行、持仓管理、交易记录"""
    
    def __init__(self, config):
        self.config = config
        self.db = Database()
        self.orders = {}  # order_id -> Order
        self.positions = {}  # symbol -> Position
        self._load_positions()
        
    def _load_positions(self):
        """从数据库加载持仓"""
        # 从数据库加载最近的持仓快照
        latest = self.db.get_latest_positions()
        if latest:
            for pos_data in latest:
                self.positions[pos_data['symbol']] = Position(**pos_data)
                
    def place_order(self, symbol: str, side: OrderSide, quantity: float,
                   price: Optional[float] = None, order_type: OrderType = OrderType.LIMIT,
                   strategy_id: Optional[str] = None, signal_type: Optional[str] = None) -> Order:
        """下单"""
        import uuid
        order = Order(
            id=str(uuid.uuid4()),
            account_id=self.config.get('ACCOUNT_ID', 'default'),
            account_type=self.config.get('ACCOUNT_TYPE', 'sim'),
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            strategy_id=strategy_id,
            signal_type=signal_type
        )
        
        # 记录订单
        self.orders[order.id] = order
        self.db.save_order(order.dict())
        logger.info(f"下单: {symbol} {side.value} {quantity} @ {price or '市价'}")
        
        # 如果是市价单或立即成交模拟，更新持仓
        if order_type == OrderType.MARKET:
            self._update_position(symbol, side, quantity, price or 0)
            
        return order
        
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if order_id in self.orders:
            order = self.orders[order_id]
            order.status = OrderStatus.CANCELLED
            self.db.update_order_status(order_id, OrderStatus.CANCELLED)
            logger.info(f"撤单: {order_id}")
            return True
        return False
        
    def _update_position(self, symbol: str, side: OrderSide, quantity: float, price: float):
        """更新持仓"""
        if side == OrderSide.BUY:
            if symbol in self.positions:
                pos = self.positions[symbol]
                total_qty = pos.quantity + quantity
                total_cost = pos.avg_price * pos.quantity + price * quantity
                pos.quantity = total_qty
                pos.avg_price = total_cost / total_qty
            else:
                self.positions[symbol] = Position(
                    symbol=symbol,
                    direction='long',
                    quantity=quantity,
                    avg_price=price,
                    current_price=price,
                    unrealized_pnl=0
                )
        else:  # SELL
            if symbol in self.positions:
                pos = self.positions[symbol]
                # 计算已实现盈亏
                realized_pnl = (price - pos.avg_price) * quantity
                pos.quantity -= quantity
                pos.realized_pnl += realized_pnl
                if pos.quantity <= 0:
                    del self.positions[symbol]
                else:
                    pos.unrealized_pnl = (pos.current_price - pos.avg_price) * pos.quantity
                    
    def get_position(self, symbol: str) -> Optional[Position]:
        """获取持仓"""
        return self.positions.get(symbol)
        
    def get_all_positions(self) -> List[Position]:
        """获取所有持仓"""
        return list(self.positions.values())
        
    def update_price(self, symbol: str, current_price: float):
        """更新持仓价格"""
        if symbol in self.positions:
            pos = self.positions[symbol]
            pos.current_price = current_price
            pos.unrealized_pnl = (current_price - pos.avg_price) * pos.quantity
            pos.last_update = datetime.now()