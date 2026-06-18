#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/order_executor.py

import uuid
from typing import Dict, List, Optional
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class SimOrder:
    """模拟订单"""
    id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0
    filled_price: float = 0
    created_at: datetime = field(default_factory=datetime.now)


class OrderExecutor:
    """订单执行器（回测模拟）"""

    def __init__(self, slippage: float = 0.001):
        self.slippage = slippage
        self.orders: Dict[str, SimOrder] = {}

    def place_order(self, symbol: str, side: OrderSide, quantity: float,
                    price: float, current_price: float) -> SimOrder:
        """下单"""
        # 计算实际成交价（含滑点）
        if side == OrderSide.BUY:
            fill_price = price * (1 + self.slippage)
        else:
            fill_price = price * (1 - self.slippage)

        order_id = str(uuid.uuid4())[:8]
        order = SimOrder(
            id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=fill_price,
            status=OrderStatus.FILLED,
            filled_quantity=quantity,
            filled_price=fill_price
        )
        self.orders[order_id] = order
        return order

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if order_id in self.orders:
            self.orders[order_id].status = OrderStatus.CANCELLED
            return True
        return False

    def get_order(self, order_id: str) -> Optional[SimOrder]:
        return self.orders.get(order_id)

    def get_all_orders(self) -> List[SimOrder]:
        return list(self.orders.values())