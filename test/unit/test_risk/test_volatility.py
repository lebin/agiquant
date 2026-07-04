#!/usr/bin/env python3
"""波动率计算器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
import numpy as np
from src.core.risk.volatility_calculator import VolatilityAdaptiveCalculator


class TestVolatilityCalculator:
    """波动率计算器测试"""

    def setup_method(self):
        self.calc = VolatilityAdaptiveCalculator(
            short_atr_period=20, long_atr_period=60, vi_threshold=0.03
        )

    def _make_prices(self, n=50, base_price=100, volatility=0.02):
        """生成测试价格数据"""
        np.random.seed(42)
        dates = pd.date_range('2026-01-01', periods=n, freq='D')
        close = base_price * (1 + np.random.randn(n) * volatility).cumprod()
        high = close * (1 + abs(np.random.randn(n) * 0.01))
        low = close * (1 - abs(np.random.randn(n) * 0.01))
        return pd.DataFrame({'high': high, 'low': low, 'close': close}, index=dates)

    def test_calculate_vi(self):
        """测试VI计算"""
        prices = self._make_prices(80)
        vi = self.calc.calculate_vi(prices)
        assert vi > 0
        assert vi < 2.0

    def test_calculate_vi_insufficient_data(self):
        """测试数据不足时VI=0"""
        prices = self._make_prices(10)
        vi = self.calc.calculate_vi(prices)
        assert vi == 0.0

    def test_position_factor_low_vi(self):
        """测试低波动率时因子=1.0"""
        factor = self.calc.calculate_position_factor(0.01)
        assert factor == 1.0

    def test_position_factor_high_vi(self):
        """测试高波动率时因子缩减"""
        factor = self.calc.calculate_position_factor(0.06)
        assert factor < 1.0
        assert abs(factor - 0.5) < 0.01  # 0.03/0.06 = 0.5

    def test_position_factor_threshold(self):
        """测试阈值处因子=1.0"""
        factor = self.calc.calculate_position_factor(0.03)
        assert factor == 1.0

    def test_get_snapshot(self):
        """测试获取快照"""
        prices = self._make_prices(80)
        snapshot = self.calc.get_snapshot("jm2609", prices)
        assert snapshot.symbol == "jm2609"
        assert snapshot.vi_value >= 0
        assert snapshot.position_factor > 0
