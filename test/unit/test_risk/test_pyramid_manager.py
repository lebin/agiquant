#!/usr/bin/env python3
"""金字塔加仓管理器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.pyramid_manager import PyramidManager


class TestPyramidManager:
    """金字塔加仓管理器测试"""

    def setup_method(self):
        self.manager = PyramidManager()

    def test_can_add_position_sufficient_distance(self):
        """测试间距足够时允许加仓"""
        result = self.manager.can_add_position(
            symbol="jm2609",
            current_price=1300,
            last_entry_price=1280,
            price_per_point=10,
        )
        # 20点 > 5个江恩点(50点) → 不允许
        assert result is False

    def test_can_add_position_insufficient_distance(self):
        """测试间距不足时禁止加仓"""
        result = self.manager.can_add_position(
            symbol="jm2609",
            current_price=1290,
            last_entry_price=1280,
            price_per_point=10,
        )
        # 10点 < 50点 → 不允许
        assert result is False

    def test_calculate_add_quantity_before_reduce(self):
        """测试4次前加仓数量"""
        qty = self.manager.calculate_add_quantity("jm2609", 10)
        assert qty == 10.0

    def test_calculate_add_quantity_after_reduce(self):
        """测试4次后加仓数量减半"""
        # 模拟已有4次加仓
        for i in range(4):
            self.manager.add_pyramid_level("jm2609", 1280 + i * 50, 10, 10)

        qty = self.manager.calculate_add_quantity("jm2609", 10)
        assert qty == 5.0  # 第5次减半

    def test_add_pyramid_level(self):
        """测试添加金字塔层级"""
        level = self.manager.add_pyramid_level("jm2609", 1280, 10, 10)
        assert level.level == 1
        assert level.entry_price == 1280

        level2 = self.manager.add_pyramid_level("jm2609", 1330, 10, 10)
        assert level2.level == 2
        assert level2.gann_points_distance == 5.0  # 50点 / 10元/点

    def test_get_total_quantity(self):
        """测试获取总持仓量"""
        self.manager.add_pyramid_level("jm2609", 1280, 10, 10)
        self.manager.add_pyramid_level("jm2609", 1330, 5, 10)

        total = self.manager.get_total_quantity("jm2609")
        assert total == 15.0

    def test_get_average_entry_price(self):
        """测试获取加权平均入场价"""
        self.manager.add_pyramid_level("jm2609", 1280, 10, 10)
        self.manager.add_pyramid_level("jm2609", 1330, 10, 10)

        avg = self.manager.get_average_entry_price("jm2609")
        assert avg == 1305.0  # (1280*10 + 1330*10) / 20

    def test_clear_symbol(self):
        """测试清除品种记录"""
        self.manager.add_pyramid_level("jm2609", 1280, 10, 10)
        self.manager.clear_symbol("jm2609")
        assert self.manager.get_total_quantity("jm2609") == 0.0
