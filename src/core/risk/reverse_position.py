#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/reverse_position.py

"""
反转头寸管理器

基于《自进化分仓风控交易系统》白皮书V9.5第五章原则5。

核心规则（白皮书原文）：
价格穿越前顶或跌破前底3个江恩点以上，并伴随反转信号日，
则反转头寸 = 平掉当前方向 + 开反向仓位。

简化条件：
1. 浮亏超过N值的50%，或价格穿越关键位3个江恩点以上
2. 且有趋势反转信号确认
"""

from dataclasses import dataclass
from typing import Optional

from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.utils.logger import logger


@dataclass
class ReverseSignal:
    """反转信号"""
    should_reverse: bool        # 是否应反转
    current_pnl: float          # 当前盈亏
    loss_ratio: float           # 亏损比例（相对于N值）
    threshold: float            # 反转阈值
    reason: str                 # 原因


class ReversePositionManager:
    """反转头寸管理器

    白皮书第五章原则5：
    价格穿越前顶或跌破前底3个江恩点以上，并伴随反转信号日。

    使用示例：
        manager = ReversePositionManager()
        signal = manager.check_reverse(
            current_pnl=-60000,
            n_value=100000,
            has_trend_reversal=True,
        )
        if signal.should_reverse:
            print("触发反转头寸")
    """

    REVERSE_LOSS_RATIO = 0.50  # 浮亏超过N值的50%触发反转
    GANN_POINTS_THRESHOLD = 3  # 价格穿越前顶/前底的江恩点阈值

    def __init__(self, n_value_engine: Optional[NValueEngine] = None,
                 gann_calculator: Optional[GannPointCalculator] = None):
        self.n_value_engine = n_value_engine or NValueEngine()
        self.gann_calculator = gann_calculator or GannPointCalculator()

    def check_reverse(
        self,
        current_pnl: float,
        n_value: float,
        has_trend_reversal: bool = True,
        price_crossed_key_level: bool = False,
    ) -> ReverseSignal:
        """检查是否触发反转头寸

        白皮书第五章原则5：
        价格穿越前顶或跌破前底3个江恩点以上，并伴随反转信号日。

        Args:
            current_pnl: 当前浮动盈亏（负=亏损）
            n_value: 当前N值
            has_trend_reversal: 是否有趋势反转信号
            price_crossed_key_level: 价格是否穿越关键位（前顶/前底）3个江恩点以上

        Returns:
            ReverseSignal: 反转信号
        """
        if n_value <= 0:
            return ReverseSignal(
                should_reverse=False,
                current_pnl=current_pnl,
                loss_ratio=0,
                threshold=self.REVERSE_LOSS_RATIO,
                reason="N值无效",
            )

        # 计算亏损比例
        loss_ratio = abs(current_pnl) / n_value if current_pnl < 0 else 0

        # 条件1：浮亏超过N值的50%
        loss_condition = current_pnl < 0 and loss_ratio >= self.REVERSE_LOSS_RATIO

        # 条件2：价格穿越关键位3个江恩点以上
        price_condition = price_crossed_key_level

        # 满足任一条件 + 趋势反转信号 → 触发反转
        should_reverse = (loss_condition or price_condition) and has_trend_reversal

        reason = ""
        if should_reverse:
            reasons = []
            if loss_condition:
                reasons.append(
                    f"浮亏{abs(current_pnl):.2f}超过N值{self.REVERSE_LOSS_RATIO:.0%}"
                    f"({n_value * self.REVERSE_LOSS_RATIO:.2f})"
                )
            if price_condition:
                reasons.append("价格穿越关键位3个江恩点以上")
            reason = " + ".join(reasons)
            logger.warning(f"反转头寸触发: {reason}")
        elif (loss_condition or price_condition) and not has_trend_reversal:
            reason = "条件满足但无趋势反转信号"

        return ReverseSignal(
            should_reverse=should_reverse,
            current_pnl=current_pnl,
            loss_ratio=loss_ratio,
            threshold=self.REVERSE_LOSS_RATIO,
            reason=reason,
        )

    def calculate_reverse_quantity(
        self,
        current_quantity: float,
        current_direction: str,
    ) -> float:
        """计算反转头寸数量

        Args:
            current_quantity: 当前持仓数量
            current_direction: 当前方向（'long' 或 'short'）

        Returns:
            反转数量（正=开多，负=开空）
        """
        if current_direction == 'long':
            return -current_quantity  # 平多 + 开空
        else:
            return current_quantity   # 平空 + 开多
