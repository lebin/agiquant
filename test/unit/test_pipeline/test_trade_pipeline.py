#!/usr/bin/env python3
"""交易管道单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
import numpy as np
from src.core.strategy.trade_pipeline import TradePipeline, RoutedSignal
from src.core.strategy.signal_router import _RoutedSignalImpl
from src.core.models.signal import TradingSignal, SignalAction, SignalType


def _make_signal(symbol="jm2609", action=SignalAction.BUY, price=1280.0):
    return TradingSignal(
        symbol=symbol,
        signal_type=SignalType.TREND_FOLLOW,
        action=action,
        price=price,
        stop_loss=1270.0,
        confidence=0.8,
        strategy_id="s01",
    )


def _make_routed(signal=None, plan_id="plan_001"):
    if signal is None:
        signal = _make_signal()
    return _RoutedSignalImpl(
        signal=signal, plan_id=plan_id, auto_execute=True
    )


def _make_prices(n=50, base=1280):
    np.random.seed(42)
    dates = pd.date_range('2026-01-01', periods=n, freq='D')
    close = base + np.cumsum(np.random.randn(n) * 2)
    high = close + abs(np.random.randn(n) * 0.5)
    low = close - abs(np.random.randn(n) * 0.5)
    opn = close + np.random.randn(n) * 0.3
    return pd.DataFrame({'open': opn, 'high': high, 'low': low, 'close': close}, index=dates)


class TestTradePipeline:
    """交易管道测试"""

    def setup_method(self):
        self.pipeline = TradePipeline()

    def test_execute_basic(self):
        """测试基本执行"""
        routed = _make_routed()
        prices = _make_prices()
        order = self.pipeline.execute(
            routed,
            plan_equity=1_000_000,
            contract_multiplier=60,
            prices_history=prices,
        )
        assert order is not None
        assert order["symbol"] == "jm2609"
        assert order["direction"] == "long"
        assert order["quantity"] > 0

    def test_execute_sell_signal(self):
        """测试卖出信号"""
        signal = _make_signal(action=SignalAction.SELL)
        routed = _make_routed(signal=signal)
        prices = _make_prices()
        order = self.pipeline.execute(
            routed,
            plan_equity=1_000_000,
            contract_multiplier=60,
            prices_history=prices,
        )
        assert order is not None
        assert order["direction"] == "short"

    def test_circuit_breaker_blocks(self):
        """测试熔断拦截"""
        self.pipeline.circuit_breaker._peak_equity = 1_000_000
        self.pipeline.circuit_breaker.update(845_000, 845_000)  # L2

        routed = _make_routed()
        order = self.pipeline.execute(
            routed,
            plan_equity=845_000,
            contract_multiplier=60,
        )
        assert order is None

    def test_gap_detector_blocks(self):
        """测试跳空拦截"""
        routed = _make_routed()
        # 构造跳空数据：前日收盘1280，今日开盘1295（跳空15点）
        prices = pd.DataFrame({
            'open': [1280, 1295],
            'high': [1290, 1300],
            'low': [1270, 1290],
            'close': [1280, 1298],
        })
        order = self.pipeline.execute(
            routed,
            plan_equity=1_000_000,
            contract_multiplier=60,
            prices_history=prices,
        )
        # 跳空15点 > 1个江恩点(约5元)，应被拦截
        assert order is None

    def test_record_trade_result(self):
        """测试成交记录"""
        self.pipeline.record_trade_result(5000, "jm2609")
        stats = self.pipeline.get_stats()
        assert stats["n_value"]["trade_count"] == 1
        assert stats["n_value"]["win_count"] == 1

    def test_on_new_bar(self):
        """测试新K线更新"""
        self.pipeline.on_new_bar()
        stats = self.pipeline.get_stats()
        assert stats["reentry_gate"]["bars_since_stop"] == 1
