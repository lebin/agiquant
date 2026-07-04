#!/usr/bin/env python3
"""
全链路交易流程集成测试

验证场景1：完整交易流程
L1回测 → N值计算 → 江恩点换算 → 仓位计算 → 下单 → 熔断检查
"""

import sys
import os
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.risk.tick_size_manager import TickSizeManager
from src.core.risk.dynamic_position_engine import DynamicPositionEngine
from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine, CircuitBreakerLevel
from src.core.risk.gap_detector import GapDetector
from src.core.risk.market_isolation_engine import MarketIsolationEngine, MarketType, CrossMarketViolationError
from src.core.account.account_tier_manager import AccountTierManager, AccountTier


class TestFullTradeFlow:
    """全链路交易流程集成测试"""

    def setup_method(self):
        self.n_value_engine = NValueEngine()
        self.gann_calc = GannPointCalculator()
        self.tick_mgr = TickSizeManager()
        self.position_engine = DynamicPositionEngine(
            n_value_engine=self.n_value_engine,
            gann_calculator=self.gann_calc,
            tick_manager=self.tick_mgr,
        )
        self.circuit_breaker = CircuitBreakerEngine()
        self.gap_detector = GapDetector()
        self.market_isolation = MarketIsolationEngine()
        self.tier_manager = AccountTierManager()

    def test_complete_trade_flow(self):
        """测试完整交易流程"""
        plan_equity = 1_000_000
        symbol = "jm2609"
        entry_price = 1280.0
        direction = "long"
        contract_multiplier = 60

        # 1. 账户等级检查
        tier = AccountTier.BACKTEST
        assert self.tier_manager.validate_trade(tier, "backtest") is True

        # 2. 市场隔离检查
        market = self.market_isolation.get_market_for_symbol(symbol)
        assert market == MarketType.FUTURES

        # 3. 跳空检查
        gap_result = self.gap_detector.check_gap_simple(
            prev_close=1275, current_open=1280, tick_size=0.5
        )
        assert gap_result.is_vetoed is False

        # 4. 熔断检查
        self.circuit_breaker._peak_equity = plan_equity
        self.circuit_breaker._plan_peak_equity = plan_equity
        assert self.circuit_breaker.can_open_position() is True

        # 5. N值计算
        n_value = self.n_value_engine.calculate_n_value(plan_equity)
        assert n_value == 100_000.0

        # 6. 仓位计算
        position = self.position_engine.calculate_position(
            plan_equity=plan_equity,
            symbol=symbol,
            entry_price=entry_price,
            direction=direction,
            contract_multiplier=contract_multiplier,
        )
        assert position > 0

        # 7. 记录交易结果
        self.n_value_engine.record_trade_result(pnl=5000, symbol=symbol)
        assert self.n_value_engine.consecutive_losses == 0

    def test_consecutive_loss_triggers_n_value_reduction(self):
        """测试连续亏损触发N值缩减"""
        plan_equity = 1_000_000

        # 初始N值
        n1 = self.n_value_engine.calculate_n_value(plan_equity)
        assert n1 == 100_000.0

        # 连续亏损2次
        self.n_value_engine.record_trade_result(-10000)
        self.n_value_engine.record_trade_result(-8000)

        # N值缩减
        assert self.n_value_engine.is_reduced is True
        n2 = self.n_value_engine.calculate_n_value(plan_equity)
        assert n2 == 50_000.0

    def test_circuit_breaker_blocks_trading(self):
        """测试熔断阻止交易"""
        self.circuit_breaker._peak_equity = 1_000_000
        self.circuit_breaker._plan_peak_equity = 1_000_000

        # 触发L1熔断（日回撤8%）
        self.circuit_breaker.update(915_000, 915_000)
        assert self.circuit_breaker.can_open_position() is False

    def test_market_isolation_prevents_cross_market(self):
        """测试市场隔离防止跨市场"""
        with pytest.raises(CrossMarketViolationError):
            self.market_isolation.validate_cross_market(
                MarketType.FUTURES, MarketType.A_STOCK
            )
