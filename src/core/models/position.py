#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/models/position.py

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel


class PositionDirection(str, Enum):
    """持仓方向"""
    LONG = "long"
    SHORT = "short"


class Position(BaseModel):
    """持仓模型"""
    symbol: str
    direction: PositionDirection = PositionDirection.LONG
    quantity: float
    avg_price: float
    current_price: float
    unrealized_pnl: float = 0
    realized_pnl: float = 0
    last_update: datetime = datetime.now()
    strategy_id: Optional[str] = None
    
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
    
    class Config:
        use_enum_values = True