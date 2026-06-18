#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/signal.py

from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class SignalType(str, Enum):
    """信号类型枚举"""
    BREAKOUT = "breakout"
    TREND_FOLLOW = "trend_follow"
    TREND_REVERSAL = "trend_reversal"
    DOUBLE_BOTTOM = "double_bottom"
    TRIPLE_BOTTOM = "triple_bottom"
    DOUBLE_TOP = "double_top"
    TRIPLE_TOP = "triple_top"
    HEAD_SHOULDER = "head_shoulder"
    RDP_TOP = "rdp_top"
    RDP_BOTTOM = "rdp_bottom"
    EXHAUSTION_GAP = "exhaustion_gap"
    RETRACEMENT = "retracement"
    FIFTY_PERCENT = "fifty_percent"
    VOLUME_CONFIRM = "volume_confirm"
    UNKNOWN = "unknown"


class SignalAction(str, Enum):
    """信号动作"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"
    FLAT = "flat"


class TradingSignal(BaseModel):
    """交易信号模型"""
    symbol: str
    signal_type: SignalType
    action: SignalAction = SignalAction.HOLD
    price: float
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    created_at: datetime = datetime.now()
    strategy_id: Optional[str] = None
    data: Optional[Dict[str, Any]] = None

    @property
    def is_buy(self) -> bool:
        """是否为买入信号"""
        return self.action in [SignalAction.BUY, SignalAction.CLOSE_SHORT]

    @property
    def is_sell(self) -> bool:
        """是否为卖出信号"""
        return self.action in [SignalAction.SELL, SignalAction.CLOSE_LONG]

    @property
    def is_hold(self) -> bool:
        """是否为持有信号"""
        return self.action == SignalAction.HOLD

    @property
    def is_flat(self) -> bool:
        """是否为清仓信号"""
        return self.action == SignalAction.FLAT

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'symbol': self.symbol,
            'signal_type': self.signal_type.value if hasattr(self.signal_type, 'value') else self.signal_type,
            'action': self.action.value if hasattr(self.action, 'value') else self.action,
            'price': self.price,
            'stop_loss': self.stop_loss,
            'target_price': self.target_price,
            'confidence': self.confidence,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'strategy_id': self.strategy_id,
            'data': self.data,
        }

    class Config:
        use_enum_values = True