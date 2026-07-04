#!/usr/bin/env python3
"""江恩点换算单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.gann_point_calculator import GannPointCalculator


class TestGannPointCalculator:
    """江恩点换算测试"""

    def setup_method(self):
        self.calc = GannPointCalculator()

    def test_n_value_to_gann_points(self):
        """测试N值换算为江恩点数"""
        # N值=100000, 每点=10元 → 10000个江恩点
        points = self.calc.n_value_to_gann_points(100000, 10)
        assert points == 10000.0

    def test_gann_points_to_price(self):
        """测试江恩点数换算为价格"""
        # 5个江恩点 × 10元/点 = 50元
        price = self.calc.gann_points_to_price(5, 10)
        assert price == 50.0

    def test_pyramid_distance(self):
        """测试金字塔加仓间距（5个江恩点）"""
        distance = self.calc.calculate_pyramid_distance(10)
        assert distance == 50.0  # 5 × 10

    def test_gap_threshold(self):
        """测试跳空否决阈值（1个江恩点）"""
        threshold = self.calc.calculate_gap_threshold(10)
        assert threshold == 10.0  # 1 × 10

    def test_entry_distance(self):
        """测试入场间距（1个江恩点）"""
        distance = self.calc.calculate_entry_distance(10)
        assert distance == 10.0

    def test_zero_price_per_point(self):
        """测试零价格每点"""
        points = self.calc.n_value_to_gann_points(100000, 0)
        assert points == 0.0

    def test_gann_points_per_n_value(self):
        """测试N值对应江恩点数"""
        assert self.calc.get_gann_points_per_n_value() == 3

    def test_pyramid_distance_points(self):
        """测试金字塔间距江恩点数"""
        assert self.calc.get_pyramid_distance_points() == 5

    def test_gap_threshold_points(self):
        """测试跳空否决阈值江恩点数"""
        assert self.calc.get_gap_threshold_points() == 1
