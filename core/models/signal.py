#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/models/signal.py
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class SignalType(str, Enum):
    BREAKOUT = "breakout"
    REVERSAL = "reversal"
    DOUBLE_BOTTOM = "double_bottom"
    TRIPLE_BOTTOM = "triple_bottom"
    RETRACEMENT = "retracement"
    EXHAUSTION_GAP = "exhaustion_gap"
    RDP_TOP = "rdp_top"
    RDP_BOTTOM = "rdp_bottom"
    UNKNOWN = "unknown"

class TradingSignal(BaseModel):
    """交易信号模型"""
    symbol: str
    signal_type: SignalType
    direction: str  # buy / sell / hold
    price: float
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None
    confidence: float = 0.5
    created_at: datetime = datetime.now()
    strategy_id: Optional[str] = None
    data: Optional[dict] = None