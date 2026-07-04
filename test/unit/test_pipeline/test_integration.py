#!/usr/bin/env python3
"""
交易管道集成测试

验证 AutoTrader + SignalRouter + TradePipeline + PlanManager 的完整协作
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.strategy.auto_trader import AutoTrader
from src.core.strategy.signal_router import SignalRouter, ExecutionMode
from src.core.strategy.trade_pipeline import TradePipeline
from src.core.strategy.plan_manager import InMemoryPlanManager
from src.core.models.signal import TradingSignal, SignalAction, SignalType


class TestAutoTraderIntegration:
    """AutoTrader 集成测试"""

    def test_backtest_mode_auto_route(self):
        """测试回测模式自动路由"""
        config = {
            'STRATEGY_ID': 'test',
            'INITIAL_CAPITAL': 1_000_000,
            'STOP_LOSS_POINTS': 10,
            'MAX_RISK_PER_TRADE': 0.10,
            'SIGNAL_CONFIRMATION_BARS': 2,
        }
        trader = AutoTrader(config, mode=ExecutionMode.BACKTEST)
        assert trader.status == 'stopped'
        assert trader.mode == ExecutionMode.BACKTEST

    def test_live_manual_mode(self):
        """测试实盘手动模式"""
        config = {
            'STRATEGY_ID': 'test',
            'INITIAL_CAPITAL': 1_000_000,
        }
        trader = AutoTrader(config, mode=ExecutionMode.LIVE_MANUAL)
        assert trader.mode == ExecutionMode.LIVE_MANUAL

    def test_strategy_lifecycle(self):
        """测试策略生命周期"""
        config = {'STRATEGY_ID': 'test', 'INITIAL_CAPITAL': 1_000_000}
        trader = AutoTrader(config)

        assert trader.status == 'stopped'
        trader.start()
        assert trader.status == 'running'
        trader.pause()
        assert trader.status == 'paused'
        trader.resume()
        assert trader.status == 'running'
        trader.stop()
        assert trader.status == 'stopped'

    def test_status_includes_pipeline_stats(self):
        """测试状态包含管道统计"""
        config = {'STRATEGY_ID': 'test', 'INITIAL_CAPITAL': 1_000_000}
        trader = AutoTrader(config)
        status = trader.get_status()
        assert 'pipeline_stats' in status
        assert 'n_value' in status['pipeline_stats']

    def test_full_signal_flow(self):
        """测试完整信号流转"""
        # 创建计划管理器
        pm = InMemoryPlanManager()
        plan = pm.create_plan(
            user_id="user1",
            name="测试计划",
            initial_capital=1_000_000,
            strategy_ids=["test"],
        )

        # 创建路由器
        router = SignalRouter(ExecutionMode.BACKTEST, pm)

        # 创建信号
        signal = TradingSignal(
            symbol="jm2609",
            signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY,
            price=1280.0,
            stop_loss=1270.0,
            confidence=0.8,
            strategy_id="test",
        )

        # 路由
        routed = router.route(signal)
        assert routed is not None
        assert routed.plan_id == plan["id"]

    def test_signal_approval_flow(self):
        """测试信号审批流程"""
        pm = InMemoryPlanManager()
        pm.create_plan(
            user_id="user1",
            name="测试",
            initial_capital=1_000_000,
            strategy_ids=["test"],
        )

        router = SignalRouter(ExecutionMode.LIVE_MANUAL, pm)
        signal = TradingSignal(
            symbol="jm2609",
            signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY,
            price=1280.0,
            confidence=0.8,
            strategy_id="test",
        )

        # 路由（应进入审批队列）
        routed = router.route(signal)
        assert routed is None

        # 获取待审批信号
        pending = router.get_pending_signals()
        assert len(pending) == 1

        # 审批通过
        routed = router.approve(pending[0].id)
        assert routed is not None

    def test_plan_auto_split(self):
        """测试计划自动分仓"""
        pm = InMemoryPlanManager()
        plan = pm.create_plan(
            user_id="user1",
            name="多市场计划",
            initial_capital=1_000_000,
            sub_plan_configs=[
                {"name": "期货", "weight": 0.6, "markets": ["futures"]},
                {"name": "股票", "weight": 0.4, "markets": ["a_stock"]},
            ],
        )

        # 验证分仓
        subs = pm._sub_plans[plan["id"]]
        assert len(subs) == 2
        assert abs(subs[0]["allocated_capital"] - 600_000) < 1
        assert abs(subs[1]["allocated_capital"] - 400_000) < 1

        # 验证市场匹配
        sp = pm.find_sub_plan(plan["id"], "jm2609")
        assert sp["name"] == "期货"
        sp = pm.find_sub_plan(plan["id"], "000001")
        assert sp["name"] == "股票"
