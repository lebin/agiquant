#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/account/tier_evaluator.py

"""
进阶评估引擎

基于《自进化分仓风控交易系统》白皮书V9.5。

评估条件：
- L1→L2: 累计N值回测收益≥30%，最大回撤≤15%
- L2→L3: 累计仿真收益≥20%，最大回撤≤10%，连续3个月盈利
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple

from src.core.account.account_tier_manager import AccountTier
from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class EvaluationResult:
    """评估结果"""
    passed: bool                    # 是否通过
    tier: AccountTier               # 目标等级
    total_return: float             # 累计收益率
    max_drawdown: float             # 最大回撤
    consecutive_profit_months: int  # 连续盈利月数（L3需要）
    reject_reason: str              # 拒绝原因
    evaluated_at: datetime = None   # 评估时间

    def __post_init__(self):
        if self.evaluated_at is None:
            self.evaluated_at = datetime.now()


class TierEvaluator:
    """进阶评估引擎

    使用示例：
        evaluator = TierEvaluator()
        result = evaluator.evaluate(
            current_tier=AccountTier.BACKTEST,
            target_tier=AccountTier.SIMULATION,
            total_return=0.35,
            max_drawdown=0.12,
        )
        if result.passed:
            print("可以进阶到L2")
    """

    def evaluate(
        self,
        current_tier: AccountTier,
        target_tier: AccountTier,
        total_return: float,
        max_drawdown: float,
        consecutive_profit_months: int = 0,
    ) -> EvaluationResult:
        """评估是否满足进阶条件

        Args:
            current_tier: 当前等级
            target_tier: 目标等级
            total_return: 累计收益率
            max_drawdown: 最大回撤
            consecutive_profit_months: 连续盈利月数（L3需要）

        Returns:
            评估结果
        """
        if target_tier == AccountTier.SIMULATION:
            return self._evaluate_l2(
                total_return, max_drawdown
            )
        elif target_tier == AccountTier.LIVE:
            return self._evaluate_l3(
                total_return, max_drawdown, consecutive_profit_months
            )
        else:
            return EvaluationResult(
                passed=False,
                tier=target_tier,
                total_return=total_return,
                max_drawdown=max_drawdown,
                consecutive_profit_months=consecutive_profit_months,
                reject_reason=f"不支持从{current_tier.value}进阶到{target_tier.value}",
            )

    def _evaluate_l2(
        self, total_return: float, max_drawdown: float
    ) -> EvaluationResult:
        """评估L2进阶条件"""
        required_return = RISK_CONSTANTS.TIER_L2_ADVANCE_RETURN
        max_allowed_dd = RISK_CONSTANTS.TIER_L2_ADVANCE_MAX_DD

        passed = total_return >= required_return and max_drawdown <= max_allowed_dd

        reason = ""
        if total_return < required_return:
            reason = f"累计收益率{total_return:.2%} < 要求{required_return:.0%}"
        elif max_drawdown > max_allowed_dd:
            reason = f"最大回撤{max_drawdown:.2%} > 允许{max_allowed_dd:.0%}"

        if passed:
            logger.info(
                f"L2进阶评估通过: 收益率={total_return:.2%}, 回撤={max_drawdown:.2%}"
            )
        else:
            logger.warning(f"L2进阶评估未通过: {reason}")

        return EvaluationResult(
            passed=passed,
            tier=AccountTier.SIMULATION,
            total_return=total_return,
            max_drawdown=max_drawdown,
            consecutive_profit_months=0,
            reject_reason=reason,
        )

    def _evaluate_l3(
        self,
        total_return: float,
        max_drawdown: float,
        consecutive_profit_months: int,
    ) -> EvaluationResult:
        """评估L3进阶条件"""
        required_return = RISK_CONSTANTS.TIER_L3_ADVANCE_RETURN
        max_allowed_dd = RISK_CONSTANTS.TIER_L3_ADVANCE_MAX_DD
        required_months = RISK_CONSTANTS.TIER_L3_ADVANCE_CONSECUTIVE_MONTHS

        conditions = []
        if total_return < required_return:
            conditions.append(f"累计收益率{total_return:.2%} < 要求{required_return:.0%}")
        if max_drawdown > max_allowed_dd:
            conditions.append(f"最大回撤{max_drawdown:.2%} > 允许{max_allowed_dd:.0%}")
        if consecutive_profit_months < required_months:
            conditions.append(
                f"连续盈利{consecutive_profit_months}月 < 要求{required_months}月"
            )

        passed = len(conditions) == 0
        reason = "; ".join(conditions) if conditions else ""

        if passed:
            logger.info(
                f"L3进阶评估通过: 收益率={total_return:.2%}, "
                f"回撤={max_drawdown:.2%}, 连续盈利={consecutive_profit_months}月"
            )
        else:
            logger.warning(f"L3进阶评估未通过: {reason}")

        return EvaluationResult(
            passed=passed,
            tier=AccountTier.LIVE,
            total_return=total_return,
            max_drawdown=max_drawdown,
            consecutive_profit_months=consecutive_profit_months,
            reject_reason=reason,
        )
