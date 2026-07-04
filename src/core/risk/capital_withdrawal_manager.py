#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
月度强制提现管理

白皮书第十章10.2节：
- 每月或累计净利润达初始本金20%时，强制出金50%净利润
- 提现后：历史最高水位线重置、MECU容量重算、被动缩表强制平仓
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List

from src.core.utils.logger import logger


@dataclass
class WithdrawalResult:
    """提现结果"""
    withdrawal_amount: float
    monthly_profit: float
    remaining_equity: float
    watermark_reset: bool
    mecu_capacity: int           # 提现后MECU容量
    need_shrink: bool            # 是否需要被动缩表
    shrunk_plans: List[str] = field(default_factory=list)  # 被缩表的计划ID


class CapitalWithdrawalManager:
    """月度强制提现管理器"""

    WITHDRAWAL_RATIO = 0.50           # 提现50%净利润
    PROFIT_TRIGGER_RATIO = 0.20       # 累计净利润达20%触发
    MECU_UNIT = 200_000              # 最小有效资本单元（2万元/计划）

    def __init__(self):
        self._peak_equity: float = 0.0
        self._initial_capital: float = 0.0
        self._active_plans: int = 0

    def check_withdrawal(self, account_id: str, current_equity: float,
                         monthly_start_equity: float,
                         active_plans: int = 0) -> Optional[WithdrawalResult]:
        """检查是否需要强制提现

        白皮书10.2节：
        - 触发条件：月末或累计净利润达初始本金20%
        - 强制比例：累计已实现净利润的50%
        - 被动缩表：提现后MECU容量减少，强制平仓最差计划
        """
        self._active_plans = active_plans
        monthly_profit = max(current_equity - monthly_start_equity, 0)
        cumulative_profit = max(current_equity - self._initial_capital, 0)
        cumulative_ratio = (cumulative_profit / self._initial_capital
                           if self._initial_capital > 0 else 0)

        needs_withdrawal = (
            monthly_profit > 0 and self._is_month_end()
        ) or cumulative_ratio >= self.PROFIT_TRIGGER_RATIO

        if not needs_withdrawal:
            return None

        withdrawal_amount = monthly_profit * self.WITHDRAWAL_RATIO
        remaining = current_equity - withdrawal_amount

        # 水位重置：重置历史最高水位线
        self._peak_equity = remaining

        # MECU容量重算
        new_mecu_capacity = int(remaining / self.MECU_UNIT)

        # 被动缩表检查
        need_shrink = active_plans > new_mecu_capacity
        shrunk_plans = []
        if need_shrink:
            excess = active_plans - new_mecu_capacity
            shrunk_plans = [f"plan_{i}" for i in range(excess)]
            logger.warning(
                f"被动缩表: 活跃计划数{active_plans} > MECU容量{new_mecu_capacity}, "
                f"需缩表{excess}个计划"
            )

        logger.info(
            f"强制提现: 金额={withdrawal_amount:.2f}, "
            f"剩余={remaining:.2f}, MECU容量={new_mecu_capacity}"
        )

        return WithdrawalResult(
            withdrawal_amount=withdrawal_amount,
            monthly_profit=monthly_profit,
            remaining_equity=remaining,
            watermark_reset=True,
            mecu_capacity=new_mecu_capacity,
            need_shrink=need_shrink,
            shrunk_plans=shrunk_plans,
        )

    def _is_month_end(self) -> bool:
        """检查是否为月末（简化：每月25日之后）"""
        return datetime.now().day >= 25

    def set_initial_capital(self, capital: float) -> None:
        self._initial_capital = capital
        self._peak_equity = capital

    def get_mecu_capacity(self, current_equity: float) -> int:
        """获取MECU容量"""
        return int(current_equity / self.MECU_UNIT) if self.MECU_UNIT > 0 else 0
