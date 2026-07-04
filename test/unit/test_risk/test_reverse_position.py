#!/usr/bin/env python3
"""反转头寸管理器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.reverse_position import ReversePositionManager


class TestReversePositionManager:
    """反转头寸管理器测试"""

    def setup_method(self):
        self.manager = ReversePositionManager()

    def test_no_reverse_with_profit(self):
        """测试盈利时不反转"""
        signal = self.manager.check_reverse(
            current_pnl=10000,
            n_value=100000,
            has_trend_reversal=True,
        )
        assert signal.should_reverse is False

    def test_no_reverse_small_loss(self):
        """测试小亏损时不反转"""
        signal = self.manager.check_reverse(
            current_pnl=-30000,
            n_value=100000,
            has_trend_reversal=True,
        )
        assert signal.should_reverse is False

    def test_reverse_with_large_loss(self):
        """测试大亏损时反转"""
        signal = self.manager.check_reverse(
            current_pnl=-60000,
            n_value=100000,
            has_trend_reversal=True,
        )
        assert signal.should_reverse is True

    def test_no_reverse_without_trend_reversal(self):
        """测试无趋势反转信号时不反转"""
        signal = self.manager.check_reverse(
            current_pnl=-60000,
            n_value=100000,
            has_trend_reversal=False,
        )
        assert signal.should_reverse is False

    def test_reverse_quantity_long(self):
        """测试多头反转数量"""
        qty = self.manager.calculate_reverse_quantity(10, 'long')
        assert qty == -10  # 平多 + 开空

    def test_reverse_quantity_short(self):
        """测试空头反转数量"""
        qty = self.manager.calculate_reverse_quantity(10, 'short')
        assert qty == 10  # 平空 + 开多
