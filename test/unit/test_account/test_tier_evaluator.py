#!/usr/bin/env python3
"""进阶评估引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.account.tier_evaluator import TierEvaluator
from src.core.account.account_tier_manager import AccountTier


class TestTierEvaluator:
    """进阶评估引擎测试"""

    def setup_method(self):
        self.evaluator = TierEvaluator()

    def test_l2_advance_pass(self):
        """测试L2进阶通过"""
        result = self.evaluator.evaluate(
            current_tier=AccountTier.BACKTEST,
            target_tier=AccountTier.SIMULATION,
            total_return=0.35,
            max_drawdown=0.12,
        )
        assert result.passed is True
        assert result.tier == AccountTier.SIMULATION

    def test_l2_advance_fail_return(self):
        """测试L2进阶失败（收益率不足）"""
        result = self.evaluator.evaluate(
            current_tier=AccountTier.BACKTEST,
            target_tier=AccountTier.SIMULATION,
            total_return=0.20,
            max_drawdown=0.12,
        )
        assert result.passed is False
        assert "收益率" in result.reject_reason

    def test_l2_advance_fail_drawdown(self):
        """测试L2进阶失败（回撤过大）"""
        result = self.evaluator.evaluate(
            current_tier=AccountTier.BACKTEST,
            target_tier=AccountTier.SIMULATION,
            total_return=0.35,
            max_drawdown=0.20,
        )
        assert result.passed is False
        assert "回撤" in result.reject_reason

    def test_l3_advance_pass(self):
        """测试L3进阶通过"""
        result = self.evaluator.evaluate(
            current_tier=AccountTier.SIMULATION,
            target_tier=AccountTier.LIVE,
            total_return=0.25,
            max_drawdown=0.08,
            consecutive_profit_months=4,
        )
        assert result.passed is True
        assert result.tier == AccountTier.LIVE

    def test_l3_advance_fail_months(self):
        """测试L3进阶失败（连续盈利月数不足）"""
        result = self.evaluator.evaluate(
            current_tier=AccountTier.SIMULATION,
            target_tier=AccountTier.LIVE,
            total_return=0.25,
            max_drawdown=0.08,
            consecutive_profit_months=2,
        )
        assert result.passed is False
        assert "连续盈利" in result.reject_reason

    def test_l3_advance_fail_multiple(self):
        """测试L3进阶失败（多个条件不满足）"""
        result = self.evaluator.evaluate(
            current_tier=AccountTier.SIMULATION,
            target_tier=AccountTier.LIVE,
            total_return=0.10,
            max_drawdown=0.25,
            consecutive_profit_months=1,
        )
        assert result.passed is False
        assert "收益率" in result.reject_reason
        assert "回撤" in result.reject_reason
