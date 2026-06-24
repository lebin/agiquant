#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/signal.py

"""
信号模型

定义交易信号相关的数据结构和枚举：
1. SignalType: 信号类型枚举
2. SignalAction: 信号动作枚举
3. TradingSignal: 交易信号数据模型
"""

from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class SignalType(str, Enum):
    """信号类型枚举"""
    BREAKOUT = "breakout"                # 突破
    TREND_FOLLOW = "trend_follow"        # 趋势跟随
    TREND_REVERSAL = "trend_reversal"    # 趋势反转
    DOUBLE_BOTTOM = "double_bottom"      # 双底
    TRIPLE_BOTTOM = "triple_bottom"      # 三重底
    DOUBLE_TOP = "double_top"            # 双顶
    TRIPLE_TOP = "triple_top"            # 三重顶
    HEAD_SHOULDER = "head_shoulder"      # 头肩顶/底
    RDP_TOP = "rdp_top"                  # 顶部反转信号日
    RDP_BOTTOM = "rdp_bottom"            # 底部反转信号日
    EXHAUSTION_GAP = "exhaustion_gap"    # 衰竭缺口
    RETRACEMENT = "retracement"          # 回调
    FIFTY_PERCENT = "fifty_percent"      # 50%回调
    VOLUME_CONFIRM = "volume_confirm"    # 成交量确认
    UNKNOWN = "unknown"                  # 未知


class SignalAction(str, Enum):
    """信号动作"""
    BUY = "buy"                          # 买入
    SELL = "sell"                        # 卖出
    HOLD = "hold"                        # 持有（不操作）
    CLOSE_LONG = "close_long"            # 平多头
    CLOSE_SHORT = "close_short"          # 平空头
    FLAT = "flat"                        # 清仓


class TradingSignal(BaseModel):
    """
    交易信号模型

    策略产生的交易信号，包含信号类型、动作、价格等信息。
    """
    symbol: str                                      # 品种代码
    signal_type: SignalType                          # 信号类型
    action: SignalAction = SignalAction.HOLD         # 信号动作
    price: float                                     # 建议价格
    stop_loss: Optional[float] = None                # 止损价格
    target_price: Optional[float] = None             # 目标价格
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)  # 置信度（0-1）
    quantity: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.now)  # 创建时间
    strategy_id: Optional[str] = None                # 策略ID
    data: Optional[Dict[str, Any]] = None            # 附加数据

    class Config:
        """Pydantic 配置"""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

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
        return {
            'symbol': self.symbol,
            'signal_type': self.signal_type.value if hasattr(self.signal_type, 'value') else self.signal_type,
            'action': self.action.value if hasattr(self.action, 'value') else self.action,
            'price': self.price,
            'stop_loss': self.stop_loss,
            'target_price': self.target_price,
            'confidence': self.confidence,
            'quantity': self.quantity,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'strategy_id': self.strategy_id,
            'data': self.data,
        }