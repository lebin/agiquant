#!/usr/bin/env python3
"""多级熔断引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.circuit_breaker_engine import (
    CircuitBreakerEngine, CircuitBreakerLevel
)


class TestCircuitBreakerEngine:
    """多级熔断引擎测试"""

    def setup_method(self):
        self.engine = CircuitBreakerEngine()
        self.engine._peak_equity = 1_000_000
        self.engine._plan_peak_equity = 1_000_000

    def test_initial_state(self):
        """测试初始状态为正常"""
        assert self.engine.current_level == CircuitBreakerLevel.NORMAL

    def test_warning_level(self):
        """测试预警级别（日回撤5%）"""
        level = self.engine.update(945_000, 945_000)
        assert level == CircuitBreakerLevel.WARNING

    def test_l1_break(self):
        """测试一级熔断（日回撤8%）"""
        level = self.engine.update(915_000, 915_000)
        assert level == CircuitBreakerLevel.L1_BREAK

    def test_l2_break(self):
        """测试二级熔断（账号级15%回撤）"""
        level = self.engine.update(845_000, 845_000)
        assert level == CircuitBreakerLevel.L2_BREAK

    def test_l3_break(self):
        """测试三级熔断（计划级20%回撤）"""
        level = self.engine.update(800_000, 795_000)
        assert level == CircuitBreakerLevel.L3_BREAK

    def test_can_open_position_normal(self):
        """测试正常状态允许开仓"""
        assert self.engine.can_open_position() is True

    def test_can_open_position_warning(self):
        """测试预警状态允许开仓"""
        self.engine.update(945_000, 945_000)
        assert self.engine.can_open_position() is True

    def test_can_open_position_l1(self):
        """测试一级熔断禁止开仓"""
        self.engine.update(915_000, 915_000)
        assert self.engine.can_open_position() is False

    def test_should_force_close_l2(self):
        """测试二级熔断触发全平"""
        self.engine.update(845_000, 845_000)
        assert self.engine.should_force_close_all() is True

    def test_permanent_termination_l3(self):
        """测试三级熔断永久终止"""
        self.engine.update(800_000, 795_000)
        assert self.engine.is_permanently_terminated() is True

    def test_state_history(self):
        """测试状态转换历史"""
        self.engine.update(945_000, 945_000)
        self.engine.update(915_000, 915_000)
        history = self.engine.get_history()
        assert len(history) == 2

    def test_reset(self):
        """测试重置"""
        self.engine.update(845_000, 845_000)
        assert self.engine.current_level == CircuitBreakerLevel.L2_BREAK
        self.engine.reset()
        assert self.engine.current_level == CircuitBreakerLevel.NORMAL
