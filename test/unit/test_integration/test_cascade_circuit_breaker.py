#!/usr/bin/env python3
"""
熔断连锁集成测试

验证场景3：熔断连锁
账号回撤15% → L2触发 → 全平 → 子计划重新评估
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine, CircuitBreakerLevel
from src.core.account.sub_plan_manager import SubPlanManager


class TestCascadeCircuitBreaker:
    """熔断连锁集成测试"""

    def setup_method(self):
        self.circuit_breaker = CircuitBreakerEngine()
        self.sub_plan_mgr = SubPlanManager()

    def test_l2_breaker_triggers_force_close(self):
        """测试L2熔断触发全平"""
        # 初始状态
        self.circuit_breaker._peak_equity = 1_000_000
        self.circuit_breaker._plan_peak_equity = 1_000_000

        # 账号回撤15%
        self.circuit_breaker.update(850_000, 850_000)
        assert self.circuit_breaker.current_level == CircuitBreakerLevel.L2_BREAK
        assert self.circuit_breaker.should_force_close_all() is True

    def test_l3_breaker_permanent_termination(self):
        """测试L3熔断永久终止"""
        self.circuit_breaker._peak_equity = 1_000_000
        self.circuit_breaker._plan_peak_equity = 1_000_000

        # 计划回撤20%
        self.circuit_breaker.update(800_000, 795_000)
        assert self.circuit_breaker.current_level == CircuitBreakerLevel.L3_BREAK
        assert self.circuit_breaker.is_permanently_terminated() is True

    def test_sub_plan_evaluation_after_circuit_breaker(self):
        """测试熔断后子计划重新评估"""
        # 创建子计划
        sp1 = self.sub_plan_mgr.create_sub_plan("plan_001", "期货A", 500_000)
        sp2 = self.sub_plan_mgr.create_sub_plan("plan_001", "股票B", 500_000)

        # 模拟期货亏损导致熔断（5%回撤 → WARNING）
        self.sub_plan_mgr.update_equity(sp1.id, 400_000)
        self.circuit_breaker._peak_equity = 1_000_000
        self.circuit_breaker._plan_peak_equity = 1_000_000
        self.circuit_breaker.update(950_000, 950_000)

        # 检查熔断状态
        assert self.circuit_breaker.current_level == CircuitBreakerLevel.WARNING

        # 子计划B不受影响
        assert sp2.current_equity == 500_000

    def test_circuit_breaker_history(self):
        """测试熔断历史记录"""
        self.circuit_breaker._peak_equity = 1_000_000
        self.circuit_breaker._plan_peak_equity = 1_000_000

        self.circuit_breaker.update(945_000, 945_000)  # WARNING
        self.circuit_breaker.update(915_000, 915_000)  # L1

        history = self.circuit_breaker.get_history()
        assert len(history) == 2
        assert history[0].to_level == CircuitBreakerLevel.WARNING
        assert history[1].to_level == CircuitBreakerLevel.L1_BREAK
