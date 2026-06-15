#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/models/order.py
from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"

class OrderType(str, Enum):
    LIMIT = "limit"
    MARKET = "market"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    FOK = "fok"
    IOC = "ioc"

class OrderStatus(str, Enum):
    PENDING = "pending"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"

class Order(BaseModel):
    """订单模型"""
    id: str
    account_id: str
    account_type: str  # sim / real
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