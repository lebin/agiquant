#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/monthly_frequency_breaker.py

"""
月度开仓频率熔断

白皮书第十章10.1节：
月度开仓>=10次则强制锁定该账号，暂停开仓直到下月1日。
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Dict, Optional, Tuple

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


class MonthlyFrequencyBreaker:
    """月度开仓频率熔断器"""

    MAX_MONTHLY_TRADES = 10

    def __init__(self):
        self._monthly_counts: Dict[str, int] = {}  # "YYYY-MM" → count

    def record_trade(self, account_id: str) -> None:
        """记录一次开仓"""
        month_key = datetime.now().strftime("%Y-%m")
        key = f"{account_id}:{month_key}"
        self._monthly_counts[key] = self._monthly_counts.get(key, 0) + 1

    def can_trade(self, account_id: str) -> Tuple[bool, str]:
        """检查本月是否还能开仓"""
        month_key = datetime.now().strftime("%Y-%m")
        key = f"{account_id}:{month_key}"
        count = self._monthly_counts.get(key, 0)

        if count >= self.MAX_MONTHLY_TRADES:
            return False, f"月度开仓已达{self.MAX_MONTHLY_TRADES}次上限"
        return True, ""

    def get_monthly_count(self, account_id: str) -> int:
        """获取本月开仓次数"""
        month_key = datetime.now().strftime("%Y-%m")
        key = f"{account_id}:{month_key}"
        return self._monthly_counts.get(key, 0)
