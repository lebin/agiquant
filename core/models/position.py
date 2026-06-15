#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/models/position.py
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class Position(BaseModel):
    """持仓模型"""
    symbol: str
    direction: str  # long / short
    quantity: float
    avg_price: float
    current_price: float
    unrealized_pnl: float
    realized_pnl: float = 0
    last_update: datetime = datetime.now()
    strategy_id: Optional[str] = None
    
    @property
    def market_value(self) -> float:
        return self.quantity * self.current_price
    
    @property
    def pnl_percent(self) -> float:
        if self.avg_price == 0:
            return 0
        return (self.current_price - self.avg_price) / self.avg_price * 100