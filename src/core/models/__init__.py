#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/models/__init__.py

"""
数据模型模块

提供系统核心数据模型（Pydantic）：
1. Order: 订单模型
2. Position: 持仓模型
3. TradingAccount: 交易账户模型
4. TradingSignal: 交易信号模型

设计原则：
- 使用 Pydantic 进行数据验证
- 不依赖任何第三方数据源 SDK
- 所有模型支持序列化/反序列化
"""

from .order import Order, OrderSide, OrderType, OrderStatus
from .position import Position, PositionDirection
from .account import TradingAccount, AccountType, AccountStatus
from .signal import TradingSignal, SignalType, SignalAction

__all__ = [
    'Order',
    'OrderSide',
    'OrderType',
    'OrderStatus',
    'Position',
    'PositionDirection',
    'TradingAccount',
    'AccountType',
    'AccountStatus',
    'TradingSignal',
    'SignalType',
    'SignalAction',
]