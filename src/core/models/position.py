#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/position.py

"""
持仓模型

定义持仓相关的数据结构和枚举：
1. PositionDirection: 持仓方向（多头/空头）
2. Position: 持仓数据模型
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PositionDirection(str, Enum):
    """持仓方向"""
    LONG = "long"        # 多头（做多）
    SHORT = "short"      # 空头（做空）


class Position(BaseModel):
    """
    持仓模型

    包含持仓的所有信息，支持序列化/反序列化。
    """
    symbol: str                                      # 品种代码
    direction: PositionDirection = PositionDirection.LONG  # 持仓方向
    quantity: float                                  # 持仓数量
    avg_price: float                                 # 持仓均价
    current_price: float                             # 当前价格
    unrealized_pnl: float = 0                        # 浮动盈亏
    realized_pnl: float = 0                          # 已实现盈亏
    last_update: datetime = Field(default_factory=datetime.now)  # 最后更新时间
    strategy_id: Optional[str] = None                # 策略ID

    class Config:
        """Pydantic 配置"""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @property
    def market_value(self) -> float:
        """市值"""
        return self.quantity * self.current_price

    @property
    def cost_basis(self) -> float:
        """成本基础"""
        return self.quantity * self.avg_price

    @property
    def pnl_percent(self) -> float:
        """盈亏百分比"""
        if self.avg_price == 0:
            return 0
        return (self.current_price - self.avg_price) / self.avg_price * 100

    @property
    def is_long(self) -> bool:
        """是否为多头"""
        return self.direction == PositionDirection.LONG

    @property
    def is_short(self) -> bool:
        """是否为空头"""
        return self.direction == PositionDirection.SHORT

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'symbol': self.symbol,
            'direction': self.direction.value if hasattr(self.direction, 'value') else self.direction,
            'qty': self.quantity,
            'avg_price': self.avg_price,
            'current_price': self.current_price,
            'unrealized_pnl': self.unrealized_pnl,
            'realized_pnl': self.realized_pnl,
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'strategy_id': self.strategy_id,
        }