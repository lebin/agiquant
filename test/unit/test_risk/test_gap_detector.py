#!/usr/bin/env python3
"""跳空检测器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.gap_detector import GapDetector


class TestGapDetector:
    """跳空检测器测试"""

    def setup_method(self):
        self.detector = GapDetector()

    def test_no_gap(self):
        """测试无跳空"""
        result = self.detector.check_gap(3000, 3002, 10)
        assert result.is_vetoed is False

    def test_small_gap(self):
        """测试小跳空（允许）"""
        result = self.detector.check_gap(3000, 3008, 10)
        assert result.is_vetoed is False

    def test_large_gap(self):
        """测试大跳空（否决）"""
        result = self.detector.check_gap(3000, 3015, 10)
        assert result.is_vetoed is True
        assert "跳空" in result.reason

    def test_gap_down(self):
        """测试向下跳空"""
        result = self.detector.check_gap(3000, 2985, 10)
        assert result.is_vetoed is True

    def test_exact_threshold(self):
        """测试恰好等于阈值（允许）"""
        result = self.detector.check_gap(3000, 3010, 10)
        assert result.is_vetoed is False

    def test_simple_check(self):
        """测试简化版跳空检测"""
        result = self.detector.check_gap_simple(3000, 3015, 1.0)
        assert result.is_vetoed is True

    def test_zero_gann_point(self):
        """测试零江恩点"""
        result = self.detector.check_gap(3000, 3015, 0)
        assert result.is_vetoed is False
