#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/silent_period_manager.py

"""
夜盘静默期管理

白皮书第七章7.1.4节：
夜盘期间（21:00~次日05:00）只执行止损挂单监控，不发起任何新开仓。
"""

from datetime import datetime, time
from typing import Tuple

from src.core.utils.logger import logger


class SilentPeriodManager:
    """夜盘静默期管理器"""

    SILENT_PERIODS = {
        "futures_night": (time(21, 0), time(5, 0)),
        "futures_morning": (time(9, 0), time(9, 5)),
        "stock_morning": (time(9, 15), time(9, 25)),
    }

    def is_silent(self, market_type: str, now: datetime = None) -> bool:
        """检查当前是否在静默期"""
        if now is None:
            now = datetime.now()

        period = self.SILENT_PERIODS.get(market_type)
        if not period:
            return False

        start, end = period
        current_time = now.time()

        if start <= end:
            return start <= current_time <= end
        else:
            return current_time >= start or current_time <= end

    def can_open_position(self, market_type: str, now: datetime = None) -> Tuple[bool, str]:
        """检查是否允许开新仓"""
        if self.is_silent(market_type, now):
            return False, f"{market_type}静默期，禁止开仓"
        return True, ""
