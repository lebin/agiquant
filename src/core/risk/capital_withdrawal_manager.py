#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/capital_withdrawal_manager.py

"""
月度强制提现管理

白皮书第十章10.2节：
- 每月或累计净利润达初始本金20%时，强制出金50%净利润
- 提现后：历史最高水位线重置、MECU容量重算、被动缩表强制平仓
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class WithdrawalResult:
    """提现结果"""
    withdrawal_amount: float
    monthly_profit: float
    remaining_equity: float
    watermark_reset: bool


class CapitalWithdrawalManager:
    """月度强制提现管理器"""

    WITHDRAWAL_RATIO = 0.50
    PROFIT_TRIGGER_RATIO = 0.20

    def __init__(self):
        self._peak_equity: float = 0.0
        self._initial_capital: float = 0.0

    def check_withdrawal(self, account_id: str, current_equity: float,
                         monthly_start_equity: float) -> Optional[WithdrawalResult]:
        """检查是否需要强制提现"""
        monthly_profit = max(current_equity - monthly_start_equity, 0)
        cumulative_profit = max(current_equity - self._initial_capital, 0)
        cumulative_ratio = cumulative_profit / self._initial_capital if self._initial_capital > 0 else 0

        needs_withdrawal = (
            monthly_profit > 0 and self._is_month_end()
        ) or cumulative_ratio >= self.PROFIT_TRIGGER_RATIO

        if not needs_withdrawal:
            return None

        withdrawal_amount = monthly_profit * self.WITHDRAWAL_RATIO
        remaining = current_equity - withdrawal_amount

        self._peak_equity = remaining
        logger.info(f"强制提现: 金额={withdrawal_amount:.2f}, 剩余={remaining:.2f}")

        return WithdrawalResult(
            withdrawal_amount=withdrawal_amount,
            monthly_profit=monthly_profit,
            remaining_equity=remaining,
            watermark_reset=True,
        )

    def _is_month_end(self) -> bool:
        """检查是否为月末（简化：每月25日之后）"""
        return datetime.now().day >= 25

    def set_initial_capital(self, capital: float) -> None:
        self._initial_capital = capital
        self._peak_equity = capital
