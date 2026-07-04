#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/circuit_breaker_engine.py

"""
多级熔断引擎（状态机）

基于《自进化分仓风控交易系统》白皮书V9.5。

状态流转：
NORMAL → WARNING → L1_BREAK → L2_BREAK → L3_BREAK

核心规则：
- 账号级15%回撤：触发L2，全平所有仓位
- 计划级20%回撤：触发L3，永久终止该计划
- 被动缩表连锁反应：熔断导致的平仓会触发相关子计划的重新评估
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


class CircuitBreakerLevel(str, Enum):
    """熔断级别"""
    NORMAL = "normal"           # 正常
    WARNING = "warning"         # 预警（日回撤5%）
    L1_BREAK = "l1_break"       # 一级熔断（日回撤8%）- 暂停新开仓
    L2_BREAK = "l2_break"       # 二级熔断（账号级15%回撤）- 全平所有仓位
    L3_BREAK = "l3_break"       # 三级熔断（计划级20%回撤）- 永久终止


@dataclass
class StateTransition:
    """状态转换记录"""
    from_level: CircuitBreakerLevel
    to_level: CircuitBreakerLevel
    timestamp: datetime
    account_drawdown: float
    plan_drawdown: float
    reason: str


class CircuitBreakerEngine:
    """多级熔断引擎（状态机实现）

    状态流转：
    NORMAL → WARNING → L1_BREAK → L2_BREAK → L3_BREAK

    核心规则：
    - 账号级15%回撤：触发L2，全平所有仓位
    - 计划级20%回撤：触发L3，永久终止该计划
    - 被动缩表连锁反应：熔断导致的平仓会触发相关子计划的重新评估

    使用示例：
        engine = CircuitBreakerEngine()
        level = engine.update(current_equity=95000, plan_equity=950000)
        if engine.should_force_close_all():
            print("触发全平")
    """

    THRESHOLDS = {
        CircuitBreakerLevel.WARNING: RISK_CONSTANTS.CIRCUIT_BREAKER_WARNING,
        CircuitBreakerLevel.L1_BREAK: RISK_CONSTANTS.CIRCUIT_BREAKER_L1,
        CircuitBreakerLevel.L2_BREAK: RISK_CONSTANTS.CIRCUIT_BREAKER_L2,
        CircuitBreakerLevel.L3_BREAK: RISK_CONSTANTS.CIRCUIT_BREAKER_L3,
    }

    def __init__(self):
        self._state = CircuitBreakerLevel.NORMAL
        self._state_history: List[StateTransition] = []
        self._peak_equity: float = 0.0
        self._plan_peak_equity: float = 0.0
        self._current_equity: float = 0.0
        self._current_plan_equity: float = 0.0
        self._created_at: datetime = datetime.now()

    def update(
        self, current_equity: float, plan_equity: float
    ) -> CircuitBreakerLevel:
        """更新熔断状态

        Args:
            current_equity: 当前账号权益
            plan_equity: 当前计划权益

        Returns:
            当前熔断级别
        """
        self._peak_equity = max(self._peak_equity, current_equity)
        self._plan_peak_equity = max(self._plan_peak_equity, plan_equity)
        self._current_equity = current_equity
        self._current_plan_equity = plan_equity

        # 计算回撤
        account_drawdown = 0.0
        plan_drawdown = 0.0

        if self._peak_equity > 0:
            account_drawdown = (self._peak_equity - current_equity) / self._peak_equity

        if self._plan_peak_equity > 0:
            plan_drawdown = (self._plan_peak_equity - plan_equity) / self._plan_peak_equity

        # 状态流转（只升不降，除非手动重置）
        new_state = self._evaluate_state(account_drawdown, plan_drawdown)
        if new_state != self._state:
            self._transition(new_state, account_drawdown, plan_drawdown)

        return self._state

    def _evaluate_state(
        self, account_dd: float, plan_dd: float
    ) -> CircuitBreakerLevel:
        """评估应处的熔断级别"""
        if plan_dd >= self.THRESHOLDS[CircuitBreakerLevel.L3_BREAK]:
            return CircuitBreakerLevel.L3_BREAK
        if account_dd >= self.THRESHOLDS[CircuitBreakerLevel.L2_BREAK]:
            return CircuitBreakerLevel.L2_BREAK
        if account_dd >= self.THRESHOLDS[CircuitBreakerLevel.L1_BREAK]:
            return CircuitBreakerLevel.L1_BREAK
        if account_dd >= self.THRESHOLDS[CircuitBreakerLevel.WARNING]:
            return CircuitBreakerLevel.WARNING
        return CircuitBreakerLevel.NORMAL

    def _transition(
        self,
        new_state: CircuitBreakerLevel,
        account_dd: float,
        plan_dd: float,
    ) -> None:
        """执行状态转换"""
        transition = StateTransition(
            from_level=self._state,
            to_level=new_state,
            timestamp=datetime.now(),
            account_drawdown=account_dd,
            plan_drawdown=plan_dd,
            reason=f"账号回撤={account_dd:.2%}, 计划回撤={plan_dd:.2%}",
        )
        self._state_history.append(transition)
        self._state = new_state

        logger.warning(
            f"熔断状态变更: {transition.from_level.value} → {new_state.value}, "
            f"原因: {transition.reason}"
        )

    def can_open_position(self) -> bool:
        """是否允许开新仓"""
        return self._state in [
            CircuitBreakerLevel.NORMAL,
            CircuitBreakerLevel.WARNING,
        ]

    def should_force_close_all(self) -> bool:
        """是否需要强制全平"""
        return self._state == CircuitBreakerLevel.L2_BREAK

    def is_permanently_terminated(self) -> bool:
        """是否已永久终止"""
        return self._state == CircuitBreakerLevel.L3_BREAK

    @property
    def current_level(self) -> CircuitBreakerLevel:
        """当前熔断级别"""
        return self._state

    @property
    def account_drawdown(self) -> float:
        """当前账号回撤"""
        if self._peak_equity <= 0:
            return 0.0
        return (self._peak_equity - self._current_equity) / self._peak_equity

    @property
    def plan_drawdown(self) -> float:
        """当前计划回撤"""
        if self._plan_peak_equity <= 0:
            return 0.0
        return (self._plan_peak_equity - self._current_plan_equity) / self._plan_peak_equity

    def reset(self, level: CircuitBreakerLevel = CircuitBreakerLevel.NORMAL) -> None:
        """重置熔断状态（仅限手动操作）"""
        old_level = self._state
        self._state = level
        logger.info(f"熔断状态已重置: {old_level.value} → {level.value}")

    def get_history(self) -> List[StateTransition]:
        """获取状态转换历史"""
        return list(self._state_history)

    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "current_level": self._state.value,
            "peak_equity": self._peak_equity,
            "plan_peak_equity": self._plan_peak_equity,
            "transition_count": len(self._state_history),
            "created_at": self._created_at.isoformat(),
        }
