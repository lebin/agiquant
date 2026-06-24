#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/order.py

"""
订单模型

定义订单相关的数据结构和枚举：
1. OrderSide: 订单方向（买入/卖出）
2. OrderType: 订单类型（限价/市价/止损等）
3. OrderStatus: 订单状态（待提交/已提交/部分成交/已成交等）
4. Order: 订单数据模型
"""

from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class OrderSide(str, Enum):
    """订单方向"""
    BUY = "buy"          # 买入
    SELL = "sell"        # 卖出


class OrderType(str, Enum):
    """订单类型"""
    LIMIT = "limit"              # 限价单
    MARKET = "market"            # 市价单
    STOP = "stop"                # 止损单
    STOP_LIMIT = "stop_limit"    # 止损限价单
    FOK = "fok"                  # 全部成交否则撤销
    IOC = "ioc"                  # 立即成交否则撤销


class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"          # 待提交
    SUBMITTED = "submitted"      # 已提交
    PARTIAL = "partial"          # 部分成交
    FILLED = "filled"            # 全部成交
    CANCELLED = "cancelled"      # 已撤销
    REJECTED = "rejected"        # 已拒绝
    TIMEOUT = "timeout"          # 超时


class Order(BaseModel):
    """
    订单模型

    包含订单的所有信息，支持序列化/反序列化。
    """
    id: str                                      # 订单ID
    account_id: str                              # 账户ID
    account_type: str                            # 账户类型（sim/real）
    symbol: str                                  # 品种代码
    side: OrderSide                              # 订单方向
    order_type: OrderType                        # 订单类型
    quantity: float                              # 订单数量
    price: Optional[float] = None                # 订单价格（限价单必填）
    stop_price: Optional[float] = None           # 止损价格（止损单必填）
    status: OrderStatus = OrderStatus.PENDING    # 订单状态
    filled_quantity: float = 0                   # 已成交数量
    filled_price: float = 0                      # 成交均价
    created_at: datetime = Field(default_factory=datetime.now)  # 创建时间
    updated_at: datetime = Field(default_factory=datetime.now)  # 更新时间
    order_ref: str = ""                          # 外部订单引用号
    strategy_id: Optional[str] = None            # 策略ID
    signal_type: Optional[str] = None            # 信号类型
    comment: Optional[str] = None                # 备注
    user_id: Optional[str] = None                # 用户ID（多租户隔离）
    idempotent_key: Optional[str] = None         # 幂等键

    class Config:
        """Pydantic 配置"""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @property
    def remaining_quantity(self) -> float:
        """剩余未成交数量"""
        return self.quantity - self.filled_quantity

    @property
    def is_completed(self) -> bool:
        """是否已完成（成交或撤销）"""
        return self.status in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]

    @property
    def is_active(self) -> bool:
        """是否活跃（等待成交）"""
        return self.status in [OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIAL]

    def to_dict(self) -> dict:
        """转换为字典"""
        return self.model_dump()