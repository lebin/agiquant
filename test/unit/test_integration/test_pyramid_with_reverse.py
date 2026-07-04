#!/usr/bin/env python3
"""
金字塔加仓+反转头寸集成测试

验证场景5：金字塔加仓
首仓 → 5江恩点后加仓 → 4次后减半 → 反转头寸
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.pyramid_manager import PyramidManager
from src.core.risk.reverse_position import ReversePositionManager
from src.core.risk.n_value_engine import NValueEngine


class TestPyramidWithReverse:
    """金字塔加仓+反转头寸集成测试"""

    def setup_method(self):
        self.pyramid = PyramidManager()
        self.reverse = ReversePositionManager()
        self.n_value_engine = NValueEngine()

    def test_pyramid_add_with_distance(self):
        """测试金字塔加仓间距验证"""
        # 首仓
        self.pyramid.add_pyramid_level("jm2609", 1280, 10, 10)

        # 间距不足（10点 < 5个江恩点=50点）
        can_add = self.pyramid.can_add_position("jm2609", 1290, 1280, 10)
        assert can_add is False

        # 间距足够（60点 > 50点）
        can_add = self.pyramid.can_add_position("jm2609", 1340, 1280, 10)
        assert can_add is True

    def test_pyramid_quantity_reduction(self):
        """测试金字塔数量递减"""
        # 前4次加仓
        for i in range(4):
            self.pyramid.add_pyramid_level("jm2609", 1280 + i * 50, 10, 10)

        # 第5次加仓数量减半
        qty = self.pyramid.calculate_add_quantity("jm2609", 10)
        assert qty == 5.0

        # 第6次继续减半
        self.pyramid.add_pyramid_level("jm2609", 1480, 5, 10)
        qty = self.pyramid.calculate_add_quantity("jm2609", 10)
        assert qty == 2.5

    def test_reverse_position_trigger(self):
        """测试反转头寸触发"""
        self.n_value_engine.calculate_n_value(1_000_000)

        # 浮亏超过N值50%
        signal = self.reverse.check_reverse(
            current_pnl=-60000,
            n_value=100000,
            has_trend_reversal=True,
        )
        assert signal.should_reverse is True

    def test_full_pyramid_reverse_flow(self):
        """测试完整金字塔+反转流程"""
        # 1. 首仓
        self.pyramid.add_pyramid_level("jm2609", 1280, 10, 10)
        assert self.pyramid.get_total_quantity("jm2609") == 10

        # 2. 第1次加仓（间距足够）
        self.pyramid.add_pyramid_level("jm2609", 1340, 10, 10)
        assert self.pyramid.get_total_quantity("jm2609") == 20

        # 3. 第2次加仓
        self.pyramid.add_pyramid_level("jm2609", 1400, 10, 10)
        assert self.pyramid.get_total_quantity("jm2609") == 30

        # 4. 检查平均入场价
        avg = self.pyramid.get_average_entry_price("jm2609")
        expected = (1280 * 10 + 1340 * 10 + 1400 * 10) / 30
        assert abs(avg - expected) < 0.01

        # 5. 模拟亏损触发反转
        signal = self.reverse.check_reverse(
            current_pnl=-50000,
            n_value=100000,
            has_trend_reversal=True,
        )
        assert signal.should_reverse is True

        # 6. 计算反转数量
        reverse_qty = self.reverse.calculate_reverse_quantity(30, "long")
        assert reverse_qty == -30  # 平多 + 开空
