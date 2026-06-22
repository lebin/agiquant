#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/order_executor.py

"""
模拟订单执行器（回测用）

功能：
1. 模拟下单（含滑点）
2. 模拟撤单
3. 订单查询

设计原则：
- 支持滑点设置
- 所有订单立即成交（模拟）
- 不依赖外部交易系统
"""

import uuid
from typing import Dict, List, Optional
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime


class OrderSide(str, Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    """订单状态"""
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
    """模拟订单执行器（回测用）"""

    def __init__(self, slippage: float = 0.001):
        """
        初始化订单执行器

        Args:
            slippage: 滑点比例
        """
        self.slippage = slippage
        self.orders: Dict[str, SimOrder] = {}

    def place_order(self, symbol: str, side: OrderSide, quantity: float,
                    price: float, current_price: float) -> SimOrder:
        """
        模拟下单

        Args:
            symbol: 品种代码
            side: 订单方向
            quantity: 数量
            price: 限价
            current_price: 当前市场价格

        Returns:
            模拟订单
        """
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
        """模拟撤单"""
        if order_id in self.orders:
            self.orders[order_id].status = OrderStatus.CANCELLED
            return True
        return False

    def get_order(self, order_id: str) -> Optional[SimOrder]:
        """获取订单"""
        return self.orders.get(order_id)

    def get_all_orders(self) -> List[SimOrder]:
        """获取所有订单"""
        return list(self.orders.values())