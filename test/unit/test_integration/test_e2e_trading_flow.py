#!/usr/bin/env python3
"""
端到端交易流程集成测试

验证白皮书V9.5完整流程：
1. 策略产生信号 → SignalRouter匹配计划
2. 信号通过TradePipeline（风控全链路）
3. 订单执行 → N值更新 → 月度计数
4. 回测模式验证
5. 审批模式验证
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine
from src.core.risk.monthly_frequency_breaker import MonthlyFrequencyBreaker
from src.core.risk.sector_exposure import SectorExposureManager
from src.core.risk.reserve_pool import ReservePoolManager
from src.core.risk.gap_detector import GapDetector
from src.core.risk.reentry_gate import ReentryGate
from src.core.strategy.trade_pipeline import TradePipeline, RoutedSignal
from src.core.strategy.signal_router import SignalRouter, ExecutionMode
from src.core.strategy.plan_manager import InMemoryPlanManager
from src.core.models.signal import TradingSignal, SignalAction, SignalType


class TestEndToEndBacktestFlow:
    """端到端回测流程"""

    def test_full_backtest_flow(self):
        """完整回测流程：信号→路由→管道→执行"""
        # 1. 创建计划
        pm = InMemoryPlanManager()
        plan = pm.create_plan("user1", "回测计划", 1_000_000, strategy_ids=["s01"])

        # 2. 创建路由器（回测模式）
        router = SignalRouter(ExecutionMode.BACKTEST, pm)

        # 3. 创建管道
        pipeline = TradePipeline()

        # 4. 产生信号
        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, stop_loss=1270.0,
            confidence=0.8, strategy_id="s01",
        )

        # 5. 路由
        routed = router.route(signal)
        assert routed is not None
        assert routed.plan_id == plan["id"]

        # 6. 管道执行
        order = pipeline.execute(
            routed, plan_equity=1_000_000, contract_multiplier=60
        )
        assert order is not None
        assert order["symbol"] == "jm2609"
        assert order["direction"] == "long"
        assert order["quantity"] > 0

    def test_signal_rejection_by_circuit_breaker(self):
        """测试熔断拒绝信号"""
        pm = InMemoryPlanManager()
        pm.create_plan("user1", "计划", 1_000_000)

        router = SignalRouter(ExecutionMode.BACKTEST, pm)
        pipeline = TradePipeline()

        # 触发L2熔断
        pipeline.circuit_breaker._peak_equity = 1_000_000
        pipeline.circuit_breaker.update(845_000, 845_000)

        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )
        routed = router.route(signal)
        order = pipeline.execute(routed, plan_equity=845_000)
        assert order is None

    def test_n_value_updates_after_trade(self):
        """测试交易后N值更新"""
        pipeline = TradePipeline()
        initial_n = pipeline.n_value_engine.calculate_n_value(1_000_000)
        assert initial_n == 100_000.0

        # 记录亏损
        pipeline.record_trade_result(-50_000, "jm2609")
        assert pipeline.n_value_engine.consecutive_losses == 1

        pipeline.record_trade_result(-30_000, "jm2609")
        assert pipeline.n_value_engine.is_reduced is True

        reduced_n = pipeline.n_value_engine.calculate_n_value(1_000_000)
        assert reduced_n == 50_000.0


class TestEndToEndLiveFlow:
    """端到端实盘流程"""

    def test_live_manual_approval_flow(self):
        """实盘手动审批流程"""
        pm = InMemoryPlanManager()
        pm.create_plan("user1", "实盘计划", 1_000_000, strategy_ids=["s01"])

        router = SignalRouter(ExecutionMode.LIVE_MANUAL, pm)
        pipeline = TradePipeline()

        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )

        # 信号进入审批队列
        routed = router.route(signal)
        assert routed is None

        # 获取待审批信号
        pending = router.get_pending_signals()
        assert len(pending) == 1

        # 审批通过
        routed = router.approve(pending[0].id)
        assert routed is not None

        # 执行
        order = pipeline.execute(routed, plan_equity=1_000_000)
        assert order is not None

    def test_live_auto_flow(self):
        """实盘自动审批流程"""
        pm = InMemoryPlanManager()
        pm.create_plan("user1", "自动计划", 1_000_000, strategy_ids=["s01"])

        router = SignalRouter(ExecutionMode.LIVE_AUTO, pm)
        pipeline = TradePipeline()

        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )

        routed = router.route(signal)
        assert routed is not None

        order = pipeline.execute(routed, plan_equity=1_000_000)
        assert order is not None


class TestEndToEndRiskFlow:
    """端到端风控流程"""

    def test_gap_detection_blocks_trade(self):
        """跳空检测阻止交易"""
        pipeline = TradePipeline()
        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )
        routed = RoutedSignal(signal=signal, plan_id="test", auto_execute=True)

        # 构造跳空数据
        prices = pd.DataFrame({
            'open': [1280, 1295],
            'high': [1290, 1300],
            'low': [1270, 1290],
            'close': [1280, 1298],
        })
        order = pipeline.execute(routed, plan_equity=1_000_000, prices_history=prices)
        assert order is None

    def test_monthly_frequency_blocks_trade(self):
        """月度频率阻止交易"""
        pipeline = TradePipeline()

        # 模拟10次交易
        for _ in range(10):
            pipeline.monthly_breaker.record_trade("plan1")

        signal = TradingSignal(
            symbol="jm2609", signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY, price=1280.0, confidence=0.8,
            strategy_id="s01",
        )
        routed = RoutedSignal(signal=signal, plan_id="plan1", auto_execute=True)
        order = pipeline.execute(routed, plan_equity=1_000_000)
        assert order is None

    def test_sector_exposure_limits(self):
        """板块敞口限制"""
        mgr = SectorExposureManager(account_equity=1_000_000)

        # 添加持仓
        mgr.record_position("black", 100_000)
        mgr.record_position("black", 80_000)

        # 检查是否超限
        ok, _ = mgr.can_open_sector("black", 30_000)
        assert ok is False

    def test_reserve_pool_rotation(self):
        """备选池轮动"""
        pool = ReservePoolManager()
        pool.add_candidate("A", 3.0, 0.9, 0.3)
        pool.add_candidate("B", 2.0, 0.7, 1.0)
        pool.add_candidate("C", 1.5, 0.5, 2.0)

        best = pool.pop_best()
        assert best.symbol == "A"
        assert pool.get_pool_size() == 2
