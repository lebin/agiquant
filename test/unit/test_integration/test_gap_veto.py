#!/usr/bin/env python3
"""
跳空否决集成测试

验证场景6：跳空否决
前日收盘3000 → 今日开盘3050 → 江恩点=10 → 跳空5点<10 → 允许
前日收盘3000 → 今日开盘3015 → 江恩点=10 → 跳空15点>10 → 否决
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.gap_detector import GapDetector
from src.core.risk.tick_size_manager import TickSizeManager
from src.core.risk.gann_point_calculator import GannPointCalculator


class TestGapVeto:
    """跳空否决集成测试"""

    def setup_method(self):
        self.detector = GapDetector()
        self.tick_mgr = TickSizeManager()
        self.gann_calc = GannPointCalculator()

    def test_small_gap_allowed(self):
        """测试小跳空允许"""
        # 前日收盘3000，今日开盘3005，江恩点=10
        result = self.detector.check_gap(3000, 3005, 10)
        assert result.is_vetoed is False

    def test_large_gap_vetoed(self):
        """测试大跳空否决"""
        # 前日收盘3000，今日开盘3015，江恩点=10
        result = self.detector.check_gap(3000, 3015, 10)
        assert result.is_vetoed is True

    def test_gap_with_tick_size(self):
        """测试使用Tick Size的跳空检测"""
        # jm2609的tick=0.5，1个江恩点≈5元
        result = self.detector.check_gap_simple(1280, 1283, 0.5)
        assert result.is_vetoed is False  # 3点 < 5点

        result = self.detector.check_gap_simple(1280, 1290, 0.5)
        assert result.is_vetoed is True   # 10点 > 5点

    def test_gap_down_vetoed(self):
        """测试向下跳空否决"""
        result = self.detector.check_gap(3000, 2985, 10)
        assert result.is_vetoed is True

    def test_exact_threshold_allowed(self):
        """测试恰好等于阈值允许"""
        result = self.detector.check_gap(3000, 3010, 10)
        assert result.is_vetoed is False
