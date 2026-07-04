#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/profit_ratio_checker.py

"""
盈亏比前置筛选

白皮书第六章6.4节：
- 首次开仓盈亏比不低于1.5:1
- 完美开仓盈亏比>=3.0:1
"""

from dataclasses import dataclass
from src.core.utils.logger import logger


@dataclass
class ProfitRatioResult:
    """盈亏比检查结果"""
    is_valid: bool
    ratio: float
    threshold: float
    reason: str


class ProfitRatioChecker:
    """盈亏比前置筛选器"""

    MIN_RATIO = 1.5
    IDEAL_RATIO = 3.0

    def check(self, entry_price: float, stop_loss: float,
              target_price: float) -> ProfitRatioResult:
        """检查盈亏比"""
        risk = abs(entry_price - stop_loss)
        reward = abs(target_price - entry_price)

        if risk <= 0:
            return ProfitRatioResult(False, 0, self.MIN_RATIO, "止损距离为0")

        ratio = reward / risk
        is_valid = ratio >= self.MIN_RATIO
        reason = "" if is_valid else f"盈亏比{ratio:.2f}<{self.MIN_RATIO}"

        return ProfitRatioResult(is_valid, ratio, self.MIN_RATIO, reason)
