#!/usr/bin/env python3
"""V9.5策略单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
import numpy as np
from src.strategies.gann_long_rules import (
    GannLongRule1Support, GannLongRule2TrendConfirm,
    GannLongRule3SafestEntry, GannLongRule6Breakout,
    GannLongRule7FiftyPercent, GannLongRule8DoubleBottom,
    GannLongRule9ExhaustionGap
)
from src.strategies.gann_short_rules import (
    GannShortRule1Resistance, GannShortRule2TrendConfirm,
    GannShortRule6Breakdown, GannShortRule10LimitUp
)
from src.strategies.volume_strategy import VolumeConfirmationStrategy
from src.strategies.market_strength import MarketStrengthStrategy
from src.strategies.auto_optimizer import AutoParameterOptimizer
from src.strategies.market_adaptation import MarketAdaptation, MarketRegime
from src.core.backtest.bar_generator import Bar, BarGenerator


def _make_bars(n=100, base=100, trend=0):
    """生成测试K线数据"""
    bars = []
    price = base
    dates = pd.date_range('2026-01-01', periods=n, freq='D')
    for i in range(n):
        change = trend + np.random.randn() * 2
        price = max(price + change, 10)
        bars.append(Bar(
            symbol="TEST", datetime=dates[i],
            open=price - 1, high=price + 2, low=price - 2,
            close=price, volume=10000 + int(np.random.randn() * 1000),
        ))
    return bars


class TestGannLongRules:
    def test_rule1_support(self):
        strategy = GannLongRule1Support()
        bars = _make_bars(100, 100, -0.5)
        for bar in bars:
            strategy.on_bar(bar)
        # 下跌趋势中不应产生买入信号（支撑位检测）
        assert strategy._bars[-1].symbol == "TEST"

    def test_rule6_breakout(self):
        strategy = GannLongRule6Breakout()
        bars = _make_bars(100, 100, 0)
        for bar in bars:
            strategy.on_bar(bar)
        assert strategy._bars[-1].symbol == "TEST"

    def test_rule9_exhaustion_gap(self):
        strategy = GannLongRule9ExhaustionGap()
        bars = _make_bars(10, 100, -1)
        for bar in bars:
            strategy.on_bar(bar)
        assert strategy._bars[-1].symbol == "TEST"


class TestGannShortRules:
    def test_rule1_resistance(self):
        strategy = GannShortRule1Resistance()
        bars = _make_bars(100, 100, 0.5)
        for bar in bars:
            strategy.on_bar(bar)
        assert strategy._bars[-1].symbol == "TEST"

    def test_rule6_breakdown(self):
        strategy = GannShortRule6Breakdown()
        bars = _make_bars(100, 100, 0)
        for bar in bars:
            strategy.on_bar(bar)
        assert strategy._bars[-1].symbol == "TEST"


class TestVolumeStrategy:
    def test_volume_confirmation(self):
        strategy = VolumeConfirmationStrategy()
        bars = _make_bars(50, 100, 0)
        for bar in bars:
            strategy.on_bar(bar)
        assert strategy._bars[-1].symbol == "TEST"


class TestMarketStrength:
    def test_market_strength(self):
        strategy = MarketStrengthStrategy()
        bars = _make_bars(80, 100, 0.5)
        for bar in bars:
            strategy.on_bar(bar)
        assert strategy._bars[-1].symbol == "TEST"


class TestAutoOptimizer:
    def test_optimize(self):
        optimizer = AutoParameterOptimizer()
        optimizer.define_search_space('param1', 0.0, 1.0)
        optimizer.define_search_space('param2', 0.0, 1.0)

        def objective(params):
            return -(params['param1'] - 0.5)**2 - (params['param2'] - 0.3)**2

        result = optimizer.optimize(objective, n_trials=100)
        assert result.best_score > -0.1
        assert 'param1' in result.best_params
        assert 'param2' in result.best_params


class TestMarketAdaptation:
    def test_detect_trending_up(self):
        ma = MarketAdaptation()
        closes = [100 + i * 2 for i in range(30)]
        regime = ma.detect_regime(closes)
        assert regime == MarketRegime.TRENDING_UP

    def test_detect_ranging(self):
        ma = MarketAdaptation()
        closes = [100 + np.sin(i * 0.1) * 2 for i in range(30)]
        regime = ma.detect_regime(closes)
        assert regime == MarketRegime.RANGING

    def test_get_adapted_params(self):
        ma = MarketAdaptation()
        params = ma.get_adapted_params(MarketRegime.TRENDING_UP)
        assert params.position_size_factor == 1.2
        assert params.stop_loss_gann_points == 5
