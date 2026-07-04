#!/usr/bin/env python3
"""板块敞口控制与备选池轮动测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.sector_exposure import SectorExposureManager
from src.core.risk.reserve_pool import ReservePoolManager
from src.core.risk.performance_radar import PerformanceAnalyzer


class TestSectorExposure:
    def setup_method(self):
        self.mgr = SectorExposureManager(account_equity=1_000_000)

    def test_can_open_within_limit(self):
        ok, _ = self.mgr.can_open_sector("black", 100_000)
        assert ok is True

    def test_can_open_exceeds_limit(self):
        self.mgr.record_position("black", 180_000)
        ok, reason = self.mgr.can_open_sector("black", 30_000)
        assert ok is False
        assert "超限" in reason

    def test_separate_sectors(self):
        self.mgr.record_position("black", 180_000)
        ok, _ = self.mgr.can_open_sector("energy", 100_000)
        assert ok is True

    def test_sector_status(self):
        self.mgr.record_position("black", 100_000)
        status = self.mgr.get_sector_status()
        assert "black" in status
        assert status["black"]["total_risk"] == 100_000


class TestReservePool:
    def setup_method(self):
        self.pool = ReservePoolManager()

    def test_add_and_get_best(self):
        self.pool.add_candidate("jm2609", profit_ratio=3.0, pattern_confidence=0.9, stop_distance_ratio=0.5)
        self.pool.add_candidate("rb2610", profit_ratio=2.0, pattern_confidence=0.7, stop_distance_ratio=1.0)
        best = self.pool.get_best_candidate()
        assert best.symbol == "jm2609"

    def test_pop_best(self):
        self.pool.add_candidate("jm2609", profit_ratio=3.0, pattern_confidence=0.9, stop_distance_ratio=0.5)
        self.pool.add_candidate("rb2610", profit_ratio=2.0, pattern_confidence=0.7, stop_distance_ratio=1.0)
        popped = self.pool.pop_best()
        assert popped.symbol == "jm2609"
        assert self.pool.get_pool_size() == 1

    def test_scoring(self):
        c = self.pool.add_candidate("test", profit_ratio=3.0, pattern_confidence=0.8, stop_distance_ratio=0.3)
        assert c.profit_ratio_score == 40.0
        assert c.pattern_score == 24.0
        assert c.stop_tolerance_score == 30.0
        assert c.total_score == 94.0


class TestPerformanceRadar:
    def setup_method(self):
        self.analyzer = PerformanceAnalyzer()

    def test_high_performance(self):
        radar = self.analyzer.calculate_radar(
            win_rate=0.65, avg_profit_ratio=2.8, max_drawdown=0.08,
            trade_frequency=40, monthly_trades=3, withdrawal_ratio=0.45
        )
        assert radar.total_score >= 80
        assert radar.should_suspend is False

    def test_low_performance(self):
        radar = self.analyzer.calculate_radar(
            win_rate=0.35, avg_profit_ratio=1.0, max_drawdown=0.25,
            trade_frequency=100, monthly_trades=20, withdrawal_ratio=0.05
        )
        assert radar.total_score < 60
        assert radar.should_suspend is True
