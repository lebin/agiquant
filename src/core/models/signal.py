#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/models/signal.py

from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class SignalType(str, Enum):
    """信号类型枚举"""
    # 趋势类
    BREAKOUT = "breakout"                    # 突破
    TREND_FOLLOW = "trend_follow"            # 趋势跟随
    TREND_REVERSAL = "trend_reversal"        # 趋势反转
    
    # 形态类
    DOUBLE_BOTTOM = "double_bottom"          # 双底
    TRIPLE_BOTTOM = "triple_bottom"          # 三重底
    DOUBLE_TOP = "double_top"                # 双顶
    TRIPLE_TOP = "triple_top"                # 三重顶
    HEAD_SHOULDER = "head_shoulder"          # 头肩顶/底
    
    # 反转类
    RDP_TOP = "rdp_top"                      # 顶部反转信号日
    RDP_BOTTOM = "rdp_bottom"                # 底部反转信号日
    EXHAUSTION_GAP = "exhaustion_gap"        # 衰竭缺口
    
    # 回调类
    RETRACEMENT = "retracement"              # 回调
    FIFTY_PERCENT = "fifty_percent"          # 50%回调
    
    # 成交量类
    VOLUME_CONFIRM = "volume_confirm"        # 成交量确认
    
    # 其他
    UNKNOWN = "unknown"                      # 未知


class SignalAction(str, Enum):
    """信号动作"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"
    FLAT = "flat"  # 清仓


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