#!/usr/bin/env python3
"""计划管理器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.strategy.plan_manager import InMemoryPlanManager
from src.core.models.signal import TradingSignal, SignalAction, SignalType


def _make_signal(symbol="jm2609", strategy_id="s01"):
    return TradingSignal(
        symbol=symbol,
        signal_type=SignalType.TREND_FOLLOW,
        action=SignalAction.BUY,
        price=1280.0,
        stop_loss=1270.0,
        confidence=0.8,
        strategy_id=strategy_id,
    )


class TestInMemoryPlanManager:
    """内存版计划管理器测试"""

    def setup_method(self):
        self.pm = InMemoryPlanManager()

    def test_create_plan(self):
        """测试创建计划"""
        plan = self.pm.create_plan(
            user_id="user1",
            name="测试计划",
            initial_capital=1_000_000,
        )
        assert plan["name"] == "测试计划"
        assert plan["initial_capital"] == 1_000_000
        assert plan["current_equity"] == 1_000_000

    def test_auto_split_by_weight(self):
        """测试按权重自动分仓"""
        plan = self.pm.create_plan(
            user_id="user1",
            name="测试计划",
            initial_capital=1_000_000,
            sub_plan_configs=[
                {"name": "期货", "weight": 0.6, "markets": ["futures"]},
                {"name": "股票", "weight": 0.4, "markets": ["a_stock"]},
            ],
        )
        subs = self.pm._sub_plans[plan["id"]]
        assert len(subs) == 2
        assert abs(subs[0]["allocated_capital"] - 600_000) < 1
        assert abs(subs[1]["allocated_capital"] - 400_000) < 1

    def test_match_signal_by_strategy(self):
        """测试按策略ID匹配计划"""
        self.pm.create_plan(
            user_id="user1",
            name="计划A",
            initial_capital=1_000_000,
            strategy_ids=["s01"],
        )
        self.pm.create_plan(
            user_id="user1",
            name="计划B",
            initial_capital=500_000,
            strategy_ids=["s10"],
        )

        signal = _make_signal(strategy_id="s01")
        plan = self.pm.match_signal(signal)
        assert plan is not None
        assert plan["name"] == "计划A"

    def test_match_signal_no_plan(self):
        """测试无匹配计划"""
        signal = _make_signal(strategy_id="s99")
        plan = self.pm.match_signal(signal)
        assert plan is None

    def test_find_sub_plan_by_market(self):
        """测试按市场匹配子计划"""
        plan = self.pm.create_plan(
            user_id="user1",
            name="测试",
            initial_capital=1_000_000,
            sub_plan_configs=[
                {"name": "期货", "weight": 0.6, "markets": ["futures"]},
                {"name": "股票", "weight": 0.4, "markets": ["a_stock"]},
            ],
        )

        # 期货品种匹配期货子计划
        sp = self.pm.find_sub_plan(plan["id"], "jm2609")
        assert sp is not None
        assert sp["name"] == "期货"

        # 股票品种匹配股票子计划
        sp = self.pm.find_sub_plan(plan["id"], "000001")
        assert sp is not None
        assert sp["name"] == "股票"

    def test_update_equity(self):
        """测试更新权益"""
        plan = self.pm.create_plan(
            user_id="user1",
            name="测试",
            initial_capital=1_000_000,
        )
        self.pm.update_equity(plan["id"], 50_000)
        updated = self.pm.get_plan(plan["id"])
        assert updated["current_equity"] == 1_050_000

    def test_default_sub_plan(self):
        """测试默认子计划创建"""
        plan = self.pm.create_plan(
            user_id="user1",
            name="测试",
            initial_capital=1_000_000,
        )
        subs = self.pm._sub_plans[plan["id"]]
        assert len(subs) == 1
        assert subs[0]["allocated_capital"] == 1_000_000
