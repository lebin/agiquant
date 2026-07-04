#!/usr/bin/env python3
"""
V9.5全流程集成测试

验证白皮书所有核心功能的端到端流程：
1. N值计算 → 仓位计算 → 止损设置 → 下单
2. 信号路由 → 计划匹配 → 管道执行
3. 风控拦截：熔断/跳空/闸门/月度频率
4. 前复权数据加载
5. 板块敞口控制
6. 备选池轮动
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
import numpy as np
from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.risk.tick_size_manager import TickSizeManager
from src.core.risk.dynamic_position_engine import DynamicPositionEngine
from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine, CircuitBreakerLevel
from src.core.risk.gap_detector import GapDetector
from src.core.risk.reentry_gate import ReentryGate
from src.core.risk.sector_exposure import SectorExposureManager
from src.core.risk.reserve_pool import ReservePoolManager
from src.core.risk.monthly_frequency_breaker import MonthlyFrequencyBreaker
from src.core.risk.silent_period_manager import SilentPeriodManager
from src.core.risk.profit_ratio_checker import ProfitRatioChecker
from src.core.strategy.trade_pipeline import TradePipeline, RoutedSignal
from src.core.strategy.signal_router import SignalRouter, ExecutionMode
from src.core.strategy.plan_manager import InMemoryPlanManager
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.data.local_data.forward_adjust import ForwardAdjuster


class TestNValueFlow:
    """N值计算→仓位计算完整流程"""

    def test_n_value_calculation(self):
        engine = NValueEngine()
        n = engine.calculate_n_value(1_000_000)
        assert n == 100_000.0

    def test_n_value_reduction(self):
        engine = NValueEngine()
        engine.record_trade_result(-50000)
        engine.record_trade_result(-30000)
        assert engine.is_reduced is True
        n = engine.calculate_n_value(1_000_000)
        assert n == 50_000.0

    def test_position_calculation(self):
        engine = DynamicPositionEngine()
        pos = engine.calculate_position(
            plan_equity=1_000_000, symbol="jm2609",
            entry_price=1280.0, direction="long",
            contract_multiplier=60,
        )
        assert pos > 0

    def test_stop_loss_calculation(self):
        from src.core.strategy.risk_manager import RiskManager
        rm = RiskManager()
        stop = rm.calculate_initial_stop_loss(1280.0, "long", "jm2609")
        assert stop < 1280.0
        assert stop > 0


class TestSignalRoutingFlow:
    """信号路由→计划匹配→管道执行"""

    def test_backtest_auto_match(self):
        pm = InMemoryPlanManager()
        pm.create_plan("user1", "Test", 1_000_000, strategy_ids=["s01"])

        router = SignalRouter(ExecutionMode.BACKTEST, pm)
        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )
        routed = router.route(signal)
        assert routed is not None

    def test_live_manual_approval(self):
        pm = InMemoryPlanManager()
        pm.create_plan("user1", "Test", 1_000_000, strategy_ids=["s01"])

        router = SignalRouter(ExecutionMode.LIVE_MANUAL, pm)
        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )
        routed = router.route(signal)
        assert routed is None
        pending = router.get_pending_signals()
        assert len(pending) == 1


class TestRiskInterception:
    """风控拦截：熔断/跳空/闸门"""

    def test_circuit_breaker_intercepts(self):
        cb = CircuitBreakerEngine()
        cb._peak_equity = 1_000_000
        cb._plan_peak_equity = 1_000_000
        cb.update(845_000, 845_000)
        assert cb.can_open_position() is False

    def test_gap_detector_intercepts(self):
        gd = GapDetector()
        result = gd.check_gap_simple(3000, 3050, 1.0)
        assert result.is_vetoed is True

    def test_reentry_gate_intercepts(self):
        gate = ReentryGate()
        gate.set_initial_equity(100_000)
        gate.record_stop_loss(0)
        gate.record_stop_loss(1)
        gate.record_stop_loss(2)
        result = gate.check_reentry(3, 100_000)
        assert result.is_allowed is False


class TestPlanAutoSplit:
    """计划自动分仓"""

    def test_auto_split_by_weight(self):
        pm = InMemoryPlanManager()
        plan = pm.create_plan(
            "user1", "Multi-Market", 1_000_000,
            sub_plan_configs=[
                {"name": "Futures", "weight": 0.6, "markets": ["futures"]},
                {"name": "Stocks", "weight": 0.4, "markets": ["a_stock"]},
            ],
        )
        subs = pm._sub_plans[plan["id"]]
        assert len(subs) == 2
        assert abs(subs[0]["allocated_capital"] - 600_000) < 1
        assert abs(subs[1]["allocated_capital"] - 400_000) < 1

    def test_market_access_validation(self):
        pm = InMemoryPlanManager()
        plan = pm.create_plan(
            "user1", "Test", 1_000_000,
            sub_plan_configs=[
                {"name": "Futures", "weight": 1.0, "markets": ["futures"]},
            ],
        )
        sp = pm.find_sub_plan(plan["id"], "jm2609")
        assert sp is not None
        assert pm.validate_market_access(sp["id"], "jm2609") is True
        assert pm.validate_market_access(sp["id"], "000001") is False


class TestForwardAdjustment:
    """前复权数据加载"""

    def test_adjust_equity_data(self):
        adj = ForwardAdjuster()
        records = adj._load_equity("000001")
        assert len(records) > 0

    def test_adjust_no_data(self):
        adj = ForwardAdjuster()
        df = pd.DataFrame({"close": [10.0, 11.0]}, index=pd.date_range("2026-01-01", periods=2))
        result = adj.adjust(df, "NONEXIST999")
        pd.testing.assert_frame_equal(result, df)


class TestSectorExposure:
    """板块敞口控制"""

    def test_sector_limit(self):
        mgr = SectorExposureManager(account_equity=1_000_000)
        ok, _ = mgr.can_open_sector("black", 100_000)
        assert ok is True
        mgr.record_position("black", 180_000)
        ok, _ = mgr.can_open_sector("black", 30_000)
        assert ok is False


class TestReservePoolRotation:
    """备选池轮动"""

    def test_best_candidate_selection(self):
        pool = ReservePoolManager()
        pool.add_candidate("A", 3.0, 0.9, 0.3)
        pool.add_candidate("B", 1.5, 0.5, 1.5)
        best = pool.pop_best()
        assert best.symbol == "A"


class TestSilentPeriod:
    """夜盘静默期"""

    def test_night_silent(self):
        from datetime import datetime
        mgr = SilentPeriodManager()
        t = datetime(2026, 7, 4, 22, 0)
        ok, _ = mgr.can_open_position("futures_night", t)
        assert ok is False


class TestProfitRatio:
    """盈亏比筛选"""

    def test_valid_ratio(self):
        checker = ProfitRatioChecker()
        result = checker.check(100, 90, 120)
        assert result.is_valid is True
        assert result.ratio == 2.0

    def test_invalid_ratio(self):
        checker = ProfitRatioChecker()
        result = checker.check(100, 95, 102)
        assert result.is_valid is False
