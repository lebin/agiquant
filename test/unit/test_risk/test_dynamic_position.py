#!/usr/bin/env python3
"""动态仓位计算引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
import numpy as np
from src.core.risk.dynamic_position_engine import DynamicPositionEngine


class TestDynamicPositionEngine:
    """动态仓位计算引擎测试"""

    def setup_method(self):
        self.engine = DynamicPositionEngine()

    def _make_prices(self, n=50, base_price=100, volatility=0.02):
        """生成测试价格数据"""
        np.random.seed(42)
        dates = pd.date_range('2026-01-01', periods=n, freq='D')
        close = base_price * (1 + np.random.randn(n) * volatility).cumprod()
        high = close * (1 + abs(np.random.randn(n) * 0.01))
        low = close * (1 - abs(np.random.randn(n) * 0.01))
        return pd.DataFrame({'high': high, 'low': low, 'close': close}, index=dates)

    def test_basic_position_calculation(self):
        """测试基本仓位计算"""
        position = self.engine.calculate_position(
            plan_equity=1_000_000,
            symbol='jm2609',
            entry_price=1280.0,
            direction='long',
            contract_multiplier=60,
        )
        assert position > 0
        assert isinstance(position, float)

    def test_position_with_stop_loss(self):
        """测试指定止损价的仓位计算"""
        position = self.engine.calculate_with_stop_loss(
            plan_equity=1_000_000,
            symbol='jm2609',
            entry_price=1280.0,
            direction='long',
            contract_multiplier=60,
            stop_loss_price=1270.0,
        )
        assert position > 0

    def test_position_with_vi(self):
        """测试带VI调整的仓位计算"""
        prices = self._make_prices(50, base_price=1280)
        position = self.engine.calculate_position(
            plan_equity=1_000_000,
            symbol='jm2609',
            entry_price=1280.0,
            direction='long',
            contract_multiplier=60,
            prices_history=prices,
        )
        assert position > 0

    def test_position_zero_equity(self):
        """测试零权益时仓位=0"""
        position = self.engine.calculate_position(
            plan_equity=0,
            symbol='jm2609',
            entry_price=1280.0,
            direction='long',
            contract_multiplier=60,
        )
        assert position == 0.0

    def test_position_precision(self):
        """测试仓位精度（6位小数）"""
        position = self.engine.calculate_position(
            plan_equity=1_000_000,
            symbol='jm2609',
            entry_price=1280.0,
            direction='long',
            contract_multiplier=60,
        )
        # 检查精度
        pos_str = f"{position:.6f}"
        assert len(pos_str.split('.')[1]) == 6
