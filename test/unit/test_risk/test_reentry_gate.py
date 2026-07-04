#!/usr/bin/env python3
"""三重熔断闸门单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.reentry_gate import ReentryGate


class TestReentryGate:
    """三重熔断闸门测试"""

    def setup_method(self):
        self.gate = ReentryGate(
            cooldown_bars=3,
            max_consecutive_stops=3,
            min_equity_ratio=0.80,
        )
        self.gate.set_initial_equity(100_000)

    def test_initial_allowed(self):
        """测试初始状态允许开仓"""
        result = self.gate.check_reentry(100, 100_000)
        assert result.is_allowed is True

    def test_cooldown_not_passed(self):
        """测试冷却期未满"""
        self.gate.record_stop_loss(100)
        result = self.gate.check_reentry(101, 100_000)
        assert result.is_allowed is False
        assert result.gate1_passed is False

    def test_cooldown_passed(self):
        """测试冷却期已满"""
        self.gate.record_stop_loss(100)
        # 经过3根K线
        for _ in range(3):
            self.gate.on_new_bar()
        result = self.gate.check_reentry(104, 100_000)
        assert result.gate1_passed is True

    def test_max_consecutive_stops(self):
        """测试连续止损上限"""
        for _ in range(3):
            self.gate.record_stop_loss(100)
        result = self.gate.check_reentry(100, 100_000)
        assert result.is_allowed is False
        assert result.gate2_passed is False

    def test_equity_health_check(self):
        """测试资金健康检查"""
        result = self.gate.check_reentry(100, 75_000)
        assert result.is_allowed is False
        assert result.gate3_passed is False

    def test_profit_resets_stops(self):
        """测试盈利重置连续止损"""
        self.gate.record_stop_loss(100)
        self.gate.record_stop_loss(101)
        assert self.gate.consecutive_stops == 2

        self.gate.record_profit()
        assert self.gate.consecutive_stops == 0

    def test_all_gates_pass(self):
        """测试所有闸门通过"""
        self.gate.record_stop_loss(100)
        for _ in range(3):
            self.gate.on_new_bar()
        result = self.gate.check_reentry(104, 100_000)
        assert result.is_allowed is True
        assert result.gate1_passed is True
        assert result.gate2_passed is True
        assert result.gate3_passed is True
