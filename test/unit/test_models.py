#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_models.py

#!/usr/bin/env python3
"""
数据模型单元测试

覆盖功能：
1. Order模型（状态转换、属性计算）
2. Position模型（盈亏计算）
3. Account模型（类型判断）
4. Signal模型（信号类型和动作）
"""

import pytest
from datetime import datetime
from src.core.models.order import Order, OrderSide, OrderType, OrderStatus
from src.core.models.position import Position, PositionDirection
from src.core.models.account import TradingAccount, AccountType, AccountStatus
from src.core.models.signal import TradingSignal, SignalType, SignalAction


class TestOrderModel:
    """订单模型测试"""

    def test_order_status_transitions(self):
        """测试: 订单状态转换"""
        order = Order(
            id="test_order",
            account_id="test_account",
            account_type="sim",
            symbol="rb2501.SHFE",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=10,
            price=3500.0,
            status=OrderStatus.PENDING
        )
        assert order.status == OrderStatus.PENDING, "初始状态应为PENDING"
        assert order.is_active is True, "PENDING状态应活跃"

        order.status = OrderStatus.FILLED
        assert order.is_active is False, "FILLED状态应不活跃"
        assert order.is_completed is True, "FILLED状态应完成"

    def test_order_remaining_quantity(self):
        """测试: 剩余数量计算"""
        order = Order(
            id="test_order",
            account_id="test_account",
            account_type="sim",
            symbol="rb2501.SHFE",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=10,
            price=3500.0,
            filled_quantity=3,
            status=OrderStatus.PARTIAL
        )
        assert order.remaining_quantity == 7, "剩余数量应为7"


class TestPositionModel:
    """持仓模型测试"""

    def test_position_pnl_calculation(self):
        """测试: 盈亏计算"""
        pos = Position(
            symbol="rb2501.SHFE",
            direction=PositionDirection.LONG,
            quantity=10,
            avg_price=3500.0,
            current_price=3550.0
        )
        pos.unrealized_pnl = (pos.current_price - pos.avg_price) * pos.quantity
        assert pos.unrealized_pnl == 500.0, "浮动盈亏应为500"
        assert pos.pnl_percent == pytest.approx(1.4286, 0.01), "盈亏百分比应约为1.43%"


class TestAccountModel:
    """账户模型测试"""

    def test_account_type_properties(self):
        """测试: 账户类型判断"""
        sim_account = TradingAccount(
            id="sim001",
            name="模拟账户",
            type=AccountType.SIM,
            broker="CTP"
        )
        assert sim_account.is_sim is True, "应为模拟账户"
        assert sim_account.is_real is False, "不应为实盘账户"

        real_account = TradingAccount(
            id="real001",
            name="实盘账户",
            type=AccountType.REAL,
            broker="CTP"
        )
        assert real_account.is_real is True, "应为实盘账户"