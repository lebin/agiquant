#!/usr/bin/env python3
"""N值引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.n_value_engine import NValueEngine


class TestNValueEngine:
    """N值引擎测试"""

    def setup_method(self):
        self.engine = NValueEngine()

    def test_initial_n_value(self):
        """测试初始N值 = 计划总权益 × 10%"""
        n_value = self.engine.calculate_n_value(1_000_000)
        assert n_value == 100_000.0

    def test_n_value_with_different_equity(self):
        """测试不同权益下的N值"""
        assert self.engine.calculate_n_value(500_000) == 50_000.0
        assert self.engine.calculate_n_value(2_000_000) == 200_000.0
        assert self.engine.calculate_n_value(0) == 0.0

    def test_consecutive_loss_triggers_reduction(self):
        """测试连续亏损触发N值缩减"""
        # 记录2次连续亏损
        self.engine.record_trade_result(-5000)
        self.engine.record_trade_result(-3000)

        # N值应缩减为5%
        assert self.engine.is_reduced is True
        n_value = self.engine.calculate_n_value(1_000_000)
        assert n_value == 50_000.0

    def test_profit_resets_consecutive_losses(self):
        """测试盈利重置连续亏损计数"""
        self.engine.record_trade_result(-5000)
        self.engine.record_trade_result(-3000)
        assert self.engine.is_reduced is True

        # 盈利后重置
        self.engine.record_trade_result(10000)
        assert self.engine.is_reduced is False
        assert self.engine.consecutive_losses == 0

    def test_single_loss_no_reduction(self):
        """测试单次亏损不触发缩减"""
        self.engine.record_trade_result(-5000)
        assert self.engine.is_reduced is False
        assert self.engine.consecutive_losses == 1

    def test_stats(self):
        """测试统计信息"""
        self.engine.record_trade_result(10000)
        self.engine.record_trade_result(-5000)
        self.engine.record_trade_result(8000)

        stats = self.engine.get_stats()
        assert stats["trade_count"] == 3
        assert stats["win_count"] == 2
        assert stats["loss_count"] == 1
        assert stats["total_pnl"] == 13000

    def test_reset(self):
        """测试重置"""
        self.engine.record_trade_result(-5000)
        self.engine.record_trade_result(-3000)
        assert self.engine.is_reduced is True

        self.engine.reset()
        assert self.engine.is_reduced is False
        assert self.engine.consecutive_losses == 0
        assert self.engine.trade_count == 0
