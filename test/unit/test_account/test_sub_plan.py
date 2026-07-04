#!/usr/bin/env python3
"""MECU子计划单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.account.sub_plan_manager import SubPlanManager, SubPlanStatus


class TestSubPlanManager:
    """MECU子计划管理测试"""

    def setup_method(self):
        self.manager = SubPlanManager()

    def test_create_sub_plan(self):
        """测试创建子计划"""
        sp = self.manager.create_sub_plan("plan_001", "期货子计划", 500_000)
        assert sp.plan_id == "plan_001"
        assert sp.allocated_capital == 500_000
        assert sp.current_equity == 500_000
        assert sp.status == SubPlanStatus.ACTIVE

    def test_allocate_market(self):
        """测试市场分配"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        result = self.manager.allocate_market(sp.id, "futures", 0.6)
        assert result is True
        assert "futures" in sp.assigned_markets
        assert sp.market_allocations["futures"] == 0.6

    def test_allocate_market_invalid_ratio(self):
        """测试无效分配比例"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        result = self.manager.allocate_market(sp.id, "futures", 1.5)
        assert result is False

    def test_validate_market_access(self):
        """测试市场权限验证"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        self.manager.allocate_market(sp.id, "futures", 1.0)

        # 期货品种应该允许
        assert self.manager.validate_market_access(sp.id, "jm2609") is True
        # 股票品种应该拒绝
        assert self.manager.validate_market_access(sp.id, "000001") is False

    def test_validate_market_access_no_restriction(self):
        """测试无市场限制时允许所有"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        # 未分配任何市场，允许所有
        assert self.manager.validate_market_access(sp.id, "jm2609") is True
        assert self.manager.validate_market_access(sp.id, "000001") is True

    def test_get_plan_equity(self):
        """测试获取计划总权益"""
        self.manager.create_sub_plan("plan_001", "子计划A", 100_000)
        self.manager.create_sub_plan("plan_001", "子计划B", 200_000)
        equity = self.manager.get_plan_equity("plan_001")
        assert equity == 300_000

    def test_update_equity(self):
        """测试更新权益"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        result = self.manager.update_equity(sp.id, 105_000)
        assert result is True
        assert sp.current_equity == 105_000
        assert sp.pnl == 5_000
        assert sp.pnl_ratio == 0.05

    def test_pause_sub_plan(self):
        """测试暂停子计划"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        result = self.manager.pause_sub_plan(sp.id)
        assert result is True
        assert sp.status == SubPlanStatus.PAUSED

    def test_terminate_sub_plan(self):
        """测试终止子计划"""
        sp = self.manager.create_sub_plan("plan_001", "测试", 100_000)
        result = self.manager.terminate_sub_plan(sp.id)
        assert result is True
        assert sp.status == SubPlanStatus.TERMINATED

    def test_list_sub_plans(self):
        """测试列出子计划"""
        self.manager.create_sub_plan("plan_001", "A", 100_000)
        self.manager.create_sub_plan("plan_001", "B", 200_000)
        self.manager.create_sub_plan("plan_002", "C", 300_000)

        plans_001 = self.manager.list_sub_plans("plan_001")
        assert len(plans_001) == 2

        plans_002 = self.manager.list_sub_plans("plan_002")
        assert len(plans_002) == 1
