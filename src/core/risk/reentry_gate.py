#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/reentry_gate.py

"""
止损后三重熔断闸门

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
止损后再次开仓需要通过三重检查：
1. 冷却期检查：止损后必须等待N根K线
2. 连续止损计数：连续止损≥3次，禁止再开仓
3. 资金健康检查：当前权益必须大于初始资金的80%
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class ReentryCheckResult:
    """重入检查结果"""
    is_allowed: bool          # 是否允许
    gate1_passed: bool        # 冷却期检查
    gate2_passed: bool        # 连续止损检查
    gate3_passed: bool        # 资金健康检查
    reason: str               # 拒绝原因


class ReentryGate:
    """止损后三重熔断闸门

    核心规则：
    止损后再次开仓需要通过三重检查：
    1. 冷却期检查：止损后必须等待N根K线
    2. 连续止损计数：连续止损≥3次，禁止再开仓
    3. 资金健康检查：当前权益必须大于初始资金的80%

    使用示例：
        gate = ReentryGate()
        result = gate.check_reentry(
            current_bar_index=100,
            current_equity=95000,
        )
        if not result.is_allowed:
            print(f"禁止开仓: {result.reason}")
    """

    def __init__(
        self,
        cooldown_bars: int = RISK_CONSTANTS.REENTRY_COOLDOWN_BARS,
        max_consecutive_stops: int = RISK_CONSTANTS.REENTRY_MAX_CONSECUTIVE_STOPS,
        min_equity_ratio: float = RISK_CONSTANTS.REENTRY_MIN_EQUITY_RATIO,
    ):
        self.cooldown_bars = cooldown_bars
        self.max_consecutive_stops = max_consecutive_stops
        self.min_equity_ratio = min_equity_ratio

        self._last_stop_bar_index: Optional[int] = None
        self._bars_since_stop: int = 0
        self._consecutive_stops: int = 0
        self._initial_equity: float = 0.0
        self._current_equity: float = 0.0

    def check_reentry(
        self,
        current_bar_index: int,
        current_equity: float,
    ) -> ReentryCheckResult:
        """检查是否允许重新开仓

        Args:
            current_bar_index: 当前K线索引
            current_equity: 当前权益

        Returns:
            ReentryCheckResult: 检查结果
        """
        self._current_equity = current_equity

        # Gate 1: 冷却期检查（无止损记录时通过）
        gate1_passed = (
            self._last_stop_bar_index is None
            or self._bars_since_stop >= self.cooldown_bars
        )

        # Gate 2: 连续止损计数
        gate2_passed = self._consecutive_stops < self.max_consecutive_stops

        # Gate 3: 资金健康检查
        gate3_passed = True
        if self._initial_equity > 0:
            equity_ratio = current_equity / self._initial_equity
            gate3_passed = equity_ratio >= self.min_equity_ratio

        is_allowed = gate1_passed and gate2_passed and gate3_passed

        # 生成拒绝原因
        reasons = []
        if not gate1_passed:
            reasons.append(
                f"冷却期未满({self._bars_since_stop}/{self.cooldown_bars})"
            )
        if not gate2_passed:
            reasons.append(
                f"连续止损已达上限({self._consecutive_stops}次)"
            )
        if not gate3_passed:
            equity_ratio = current_equity / self._initial_equity
            reasons.append(
                f"权益低于阈值({equity_ratio:.2%} < {self.min_equity_ratio:.0%})"
            )

        reason = "; ".join(reasons) if reasons else "通过三重检查"

        if not is_allowed:
            logger.warning(f"三重闸门拒绝: {reason}")

        return ReentryCheckResult(
            is_allowed=is_allowed,
            gate1_passed=gate1_passed,
            gate2_passed=gate2_passed,
            gate3_passed=gate3_passed,
            reason=reason,
        )

    def record_stop_loss(self, current_bar_index: int) -> None:
        """记录止损事件

        Args:
            current_bar_index: 止损时的K线索引
        """
        self._last_stop_bar_index = current_bar_index
        self._bars_since_stop = 0
        self._consecutive_stops += 1
        logger.info(
            f"止损记录: 连续止损={self._consecutive_stops}, "
            f"冷却期重置"
        )

    def record_profit(self) -> None:
        """记录盈利（重置连续止损计数）"""
        if self._consecutive_stops > 0:
            logger.info(f"盈利重置连续止损: {self._consecutive_stops} → 0")
        self._consecutive_stops = 0

    def on_new_bar(self) -> None:
        """新K线时更新冷却计数"""
        self._bars_since_stop += 1

    def set_initial_equity(self, equity: float) -> None:
        """设置初始权益"""
        self._initial_equity = equity

    def reset(self) -> None:
        """重置闸门状态"""
        self._last_stop_bar_index = None
        self._bars_since_stop = 0
        self._consecutive_stops = 0
        logger.info("三重闸门已重置")

    @property
    def consecutive_stops(self) -> int:
        """连续止损次数"""
        return self._consecutive_stops

    @property
    def bars_since_stop(self) -> int:
        """距上次止损的K线数"""
        return self._bars_since_stop

    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "cooldown_bars": self.cooldown_bars,
            "max_consecutive_stops": self.max_consecutive_stops,
            "min_equity_ratio": self.min_equity_ratio,
            "consecutive_stops": self._consecutive_stops,
            "bars_since_stop": self._bars_since_stop,
            "initial_equity": self._initial_equity,
            "current_equity": self._current_equity,
        }
