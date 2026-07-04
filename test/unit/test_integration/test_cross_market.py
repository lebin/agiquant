#!/usr/bin/env python3
"""
跨市场隔离集成测试

验证场景2：跨市场隔离
期货子计划亏损 → 验证不能从A股子计划调资金
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pytest
from src.core.risk.market_isolation_engine import (
    MarketIsolationEngine, MarketType, CrossMarketViolationError
)
from src.core.account.sub_plan_manager import SubPlanManager


class TestCrossMarketIsolation:
    """跨市场隔离集成测试"""

    def setup_method(self):
        self.isolation = MarketIsolationEngine()
        self.sub_plan_mgr = SubPlanManager()

    def test_futures_cannot_access_stock_market(self):
        """测试期货不能访问股票市场"""
        # 创建期货子计划
        sp = self.sub_plan_mgr.create_sub_plan("plan_001", "期货", 500_000)
        self.sub_plan_mgr.allocate_market(sp.id, "futures", 1.0)

        # 验证：期货子计划不能交易股票
        assert self.sub_plan_mgr.validate_market_access(sp.id, "jm2609") is True
        assert self.sub_plan_mgr.validate_market_access(sp.id, "000001") is False

    def test_stock_cannot_access_futures_market(self):
        """测试股票不能访问期货市场"""
        sp = self.sub_plan_mgr.create_sub_plan("plan_001", "股票", 500_000)
        self.sub_plan_mgr.allocate_market(sp.id, "a_stock", 1.0)

        assert self.sub_plan_mgr.validate_market_access(sp.id, "000001") is True
        assert self.sub_plan_mgr.validate_market_access(sp.id, "jm2609") is False

    def test_multi_market_sub_plan(self):
        """测试多市场子计划"""
        sp = self.sub_plan_mgr.create_sub_plan("plan_001", "混合", 500_000)
        self.sub_plan_mgr.allocate_market(sp.id, "futures", 0.6)
        self.sub_plan_mgr.allocate_market(sp.id, "a_stock", 0.4)

        assert self.sub_plan_mgr.validate_market_access(sp.id, "jm2609") is True
        assert self.sub_plan_mgr.validate_market_access(sp.id, "000001") is True
        assert self.sub_plan_mgr.validate_market_access(sp.id, "AAPL") is False

    def test_sub_plan_capital_isolation(self):
        """测试子计划资金隔离"""
        sp1 = self.sub_plan_mgr.create_sub_plan("plan_001", "期货A", 300_000)
        sp2 = self.sub_plan_mgr.create_sub_plan("plan_001", "股票B", 200_000)

        # 模拟期货亏损
        self.sub_plan_mgr.update_equity(sp1.id, 250_000)

        # 股票子计划不受影响
        assert sp2.current_equity == 200_000

        # 计划总权益
        total = self.sub_plan_mgr.get_plan_equity("plan_001")
        assert total == 450_000  # 250000 + 200000
