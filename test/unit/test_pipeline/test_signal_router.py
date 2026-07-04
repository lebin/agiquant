#!/usr/bin/env python3
"""信号路由器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.strategy.signal_router import SignalRouter, ExecutionMode, PendingSignal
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


class TestSignalRouter:
    """信号路由器测试"""

    def setup_method(self):
        self.router = SignalRouter(ExecutionMode.BACKTEST)

    def test_backtest_auto_route(self):
        """测试回测模式自动路由"""
        signal = _make_signal()
        routed = self.router.route(signal)
        assert routed is not None
        assert routed.signal.symbol == "jm2609"
        assert routed.auto_execute is True

    def test_hold_signal_ignored(self):
        """测试HOLD信号被忽略"""
        signal = _make_signal(action=SignalAction.HOLD)
        routed = self.router.route(signal)
        assert routed is None

    def test_invalid_price_rejected(self):
        """测试无效价格被拒绝"""
        signal = _make_signal(price=-100)
        routed = self.router.route(signal)
        assert routed is None

    def test_live_manual_enqueues(self):
        """测试实盘手动模式信号进入审批队列"""
        router = SignalRouter(ExecutionMode.LIVE_MANUAL)
        signal = _make_signal()
        routed = router.route(signal)
        assert routed is None
        pending = router.get_pending_signals()
        assert len(pending) == 1

    def test_approve_signal(self):
        """测试审批通过"""
        router = SignalRouter(ExecutionMode.LIVE_MANUAL)
        signal = _make_signal()
        router.route(signal)

        pending = router.get_pending_signals()
        routed = router.approve(pending[0].id)
        assert routed is not None
        assert routed.auto_execute is True

    def test_reject_signal(self):
        """测试审批拒绝"""
        router = SignalRouter(ExecutionMode.LIVE_MANUAL)
        signal = _make_signal()
        router.route(signal)

        pending = router.get_pending_signals()
        result = router.reject(pending[0].id)
        assert result is True
        assert pending[0].status == "rejected"

    def test_approval_timeout(self):
        """测试审批超时"""
        router = SignalRouter(ExecutionMode.LIVE_MANUAL)
        signal = _make_signal()
        router.route(signal)

        pending = router.get_pending_signals()
        # 手动设置过期
        pending[0].expires_at = pending[0].expires_at.replace(
            year=2020
        )
        # 获取时自动过期
        router.get_pending_signals()
        assert pending[0].status == "expired"

    def test_simulation_auto_route(self):
        """测试仿真模式自动路由"""
        router = SignalRouter(ExecutionMode.SIMULATION)
        signal = _make_signal()
        routed = router.route(signal)
        assert routed is not None

    def test_history(self):
        """测试路由历史"""
        signal = _make_signal()
        self.router.route(signal)
        assert len(self.router.history) == 1
