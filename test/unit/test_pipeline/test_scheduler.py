#!/usr/bin/env python3
"""交易调度器测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from datetime import datetime, time
from src.core.strategy.trading_scheduler import TradingScheduler, SchedulerPhase
from src.core.strategy.scheduler_factory import create_standard_scheduler


class TestTradingScheduler:
    def setup_method(self):
        self.scheduler = TradingScheduler()

    def test_create_scheduler(self):
        assert self.scheduler is not None
        assert self.scheduler.current_phase == SchedulerPhase.IDLE

    def test_register_task(self):
        self.scheduler.register_task("test_task", SchedulerPhase.PRE_MARKET, lambda: None)
        status = self.scheduler.get_status()
        assert status["task_count"] == 1

    def test_determine_phase_pre_market(self):
        # Mock: 盘前
        self.scheduler._current_phase = SchedulerPhase.PRE_MARKET
        assert self.scheduler.current_phase == SchedulerPhase.PRE_MARKET

    def test_run_now(self):
        executed = []
        self.scheduler.register_task("test", SchedulerPhase.PRE_MARKET, lambda: executed.append(True))
        self.scheduler.run_now(SchedulerPhase.PRE_MARKET)
        assert len(executed) == 1

    def test_status(self):
        status = self.scheduler.get_status()
        assert "running" in status
        assert "current_phase" in status
        assert "task_count" in status


class TestSchedulerFactory:
    def test_create_standard_scheduler(self):
        scheduler = create_standard_scheduler()
        assert scheduler is not None
        status = scheduler.get_status()
        assert status["task_count"] >= 5
