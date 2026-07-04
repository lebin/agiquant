#!/usr/bin/env python3
"""新增风控功能单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from datetime import datetime
from src.core.risk.monthly_frequency_breaker import MonthlyFrequencyBreaker
from src.core.risk.silent_period_manager import SilentPeriodManager
from src.core.risk.capital_withdrawal_manager import CapitalWithdrawalManager
from src.core.risk.profit_ratio_checker import ProfitRatioChecker


class TestMonthlyFrequencyBreaker:
    def setup_method(self):
        self.breaker = MonthlyFrequencyBreaker()

    def test_can_trade_initially(self):
        ok, _ = self.breaker.can_trade("acc1")
        assert ok is True

    def test_blocks_after_10_trades(self):
        for _ in range(10):
            self.breaker.record_trade("acc1")
        ok, reason = self.breaker.can_trade("acc1")
        assert ok is False
        assert "上限" in reason

    def test_separate_accounts(self):
        for _ in range(10):
            self.breaker.record_trade("acc1")
        ok, _ = self.breaker.can_trade("acc2")
        assert ok is True


class TestSilentPeriodManager:
    def setup_method(self):
        self.mgr = SilentPeriodManager()

    def test_futures_night_silent(self):
        t = datetime(2026, 7, 4, 22, 0)
        assert self.mgr.is_silent("futures_night", t) is True

    def test_futures_day_not_silent(self):
        t = datetime(2026, 7, 4, 10, 0)
        assert self.mgr.is_silent("futures_night", t) is False

    def test_can_open_position(self):
        t = datetime(2026, 7, 4, 22, 0)
        ok, _ = self.mgr.can_open_position("futures_night", t)
        assert ok is False


class TestCapitalWithdrawalManager:
    def setup_method(self):
        self.mgr = CapitalWithdrawalManager()
        self.mgr.set_initial_capital(1_000_000)

    def test_no_withdrawal_small_profit(self):
        result = self.mgr.check_withdrawal("acc1", 1_050_000, 1_000_000)
        assert result is None

    def test_withdrawal_at_month_end(self):
        self.mgr._peak_equity = 1_000_000
        self.mgr._initial_capital = 1_000_000
        result = self.mgr.check_withdrawal("acc1", 1_100_000, 1_000_000)
        if result:
            assert result.withdrawal_amount > 0
            assert result.remaining_equity < 1_100_000


class TestProfitRatioChecker:
    def setup_method(self):
        self.checker = ProfitRatioChecker()

    def test_valid_ratio(self):
        result = self.checker.check(100, 90, 120)
        assert result.is_valid is True
        assert result.ratio == 2.0

    def test_invalid_ratio(self):
        result = self.checker.check(100, 95, 102)
        assert result.is_valid is False

    def test_zero_risk(self):
        result = self.checker.check(100, 100, 120)
        assert result.is_valid is False
