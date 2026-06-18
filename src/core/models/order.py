#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/order.py

from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class OrderSide(str, Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """订单类型"""
    LIMIT = "limit"
    MARKET = "market"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    FOK = "fok"
    IOC = "ioc"


class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


class Order(BaseModel):
    """订单模型"""
    id: str
    account_id: str
    account_type: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0
    filled_price: float = 0
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
    order_ref: str = ""
    strategy_id: Optional[str] = None
    signal_type: Optional[str] = None
    comment: Optional[str] = None

    class Config:
        use_enum_values = True

    @property
    def remaining_quantity(self) -> float:
        """剩余未成交数量"""
        return self.quantity - self.filled_quantity

    @property
    def is_completed(self) -> bool:
        """是否已完成（成交或撤销）"""
        return self.status in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]

    def to_dict(self) -> dict:
        """转换为字典"""
        return self.dict()