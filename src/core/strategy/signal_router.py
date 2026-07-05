#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/signal_router.py

"""
信号路由器

根据执行模式将信号路由到合适的计划：
- 回测/仿真：自动匹配计划，无需审批
- 实盘默认：信号进入审批队列，人工审批后执行
- 实盘可配置：自动审批+自动下单

审批队列支持超时自动过期（默认30分钟）。
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import uuid4

import asyncio
from src.core.models.signal import TradingSignal, SignalAction
from src.core.notification.realtime_hub import realtime_hub, EventTopic
from src.core.utils.logger import logger


def _safe_emit(topic: str, data: dict):
    """安全地发射实时事件（兼容同步/异步上下文）"""
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(realtime_hub.publish(topic, data))
    except RuntimeError:
        pass  # 无运行事件循环时静默忽略（测试/同步场景）


class ExecutionMode(str, Enum):
    """执行模式"""
    BACKTEST = "backtest"          # 回测
    SIMULATION = "simulation"      # 内部仿真
    LIVE_AUTO = "live_auto"        # 实盘自动审批
    LIVE_MANUAL = "live_manual"    # 实盘手动审批（默认）


@dataclass
class PendingSignal:
    """审批队列中的信号"""
    id: str
    signal: TradingSignal
    matched_plan_id: Optional[str] = None
    status: str = "pending"        # pending/approved/rejected/expired
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = None
    user_id: str = ""

    def __post_init__(self):
        if self.expires_at is None:
            self.expires_at = datetime.now() + timedelta(minutes=30)

    @property
    def is_expired(self) -> bool:
        return datetime.now() > self.expires_at


class SignalRouter:
    """信号路由器

    核心职责：
    1. 根据执行模式决定信号路由方式
    2. 自动匹配计划（回测/仿真/实盘自动）
    3. 管理审批队列（实盘手动）
    4. 提供审批/拒绝接口

    使用示例：
        router = SignalRouter(ExecutionMode.LIVE_MANUAL, plan_manager)
        routed = router.route(signal)
        if routed is None:
            # 信号进入审批队列
            pending = router.get_pending_signals(user_id="user1")
        else:
            # 自动执行
            pipeline.execute(routed, plan_equity=100000)
    """

    def __init__(self, mode: ExecutionMode, plan_matcher=None):
        """
        Args:
            mode: 执行模式
            plan_matcher: 计划匹配器，需实现 match_signal(signal) -> plan
        """
        self.mode = mode
        self.plan_matcher = plan_matcher
        self._pending: Dict[str, PendingSignal] = {}
        self._history: List = []

    def route(self, signal: TradingSignal) -> Optional[object]:
        """主路由入口

        Args:
            signal: 策略产生的交易信号

        Returns:
            RoutedSignal: 已路由信号（可执行）
            None: 信号被拒绝或进入审批队列
        """
        # HOLD信号直接忽略
        if signal.action == SignalAction.HOLD:
            return None

        # 基础验证
        if not self._validate(signal):
            return None

        # 匹配计划
        plan = self._match_plan(signal)
        if not plan:
            logger.warning(
                f"无匹配计划: {signal.symbol} "
                f"strategy={signal.strategy_id}"
            )
            return None

        # 根据模式路由
        if self.mode in (
            ExecutionMode.BACKTEST,
            ExecutionMode.SIMULATION,
            ExecutionMode.LIVE_AUTO,
        ):
            return self._to_routed(signal, plan, auto_execute=True)

        # LIVE_MANUAL: 加入审批队列
        result = self._enqueue(signal, plan)
        # 实时推送新信号事件
        _safe_emit(EventTopic.TRADE_SIGNAL, {
            "event": "new",
            "symbol": signal.symbol,
            "action": signal.action.value if hasattr(signal.action, 'value') else str(signal.action),
            "price": signal.price,
            "strategy_id": signal.strategy_id,
            "mode": self.mode.value,
        })
        return result

    def approve(self, signal_id: str) -> Optional[object]:
        """审批通过（仅LIVE_MANUAL模式调用）

        Args:
            signal_id: 待审批信号ID

        Returns:
            RoutedSignal: 审批通过后的已路由信号
            None: 信号不存在或已过期
        """
        pending = self._pending.get(signal_id)
        if not pending or pending.status != "pending":
            return None

        if pending.is_expired:
            pending.status = "expired"
            logger.info(f"信号已过期: {signal_id}")
            return None

        pending.status = "approved"
        logger.info(f"信号审批通过: {signal_id}")
        # 实时推送审批事件
        _safe_emit(EventTopic.TRADE_SIGNAL, {
            "event": "approved",
            "signal_id": signal_id,
            "symbol": pending.signal.symbol,
            "action": pending.signal.action.value if hasattr(pending.signal.action, 'value') else str(pending.signal.action),
            "plan_id": pending.matched_plan_id,
        })
        return self._to_routed(
            pending.signal, pending.matched_plan_id, auto_execute=True
        )

    def reject(self, signal_id: str) -> bool:
        """审批拒绝

        Args:
            signal_id: 待审批信号ID

        Returns:
            是否成功拒绝
        """
        pending = self._pending.get(signal_id)
        if not pending:
            return False
        pending.status = "rejected"
        logger.info(f"信号审批拒绝: {signal_id}")
        # 实时推送拒绝事件
        _safe_emit(EventTopic.TRADE_SIGNAL, {
            "event": "rejected",
            "signal_id": signal_id,
            "symbol": pending.signal.symbol,
        })
        return True

    def get_pending_signals(self, user_id: str = None) -> list:
        """获取待审批信号列表

        Args:
            user_id: 用户ID（可选，为空返回所有）

        Returns:
            待审批信号列表
        """
        self._expire_old_signals()
        signals = [
            s for s in self._pending.values()
            if s.status == "pending"
        ]
        if user_id:
            signals = [s for s in signals if s.user_id == user_id]
        return signals

    def _validate(self, signal: TradingSignal) -> bool:
        """信号基础验证"""
        if not signal.symbol:
            logger.warning("信号缺少品种代码")
            return False
        if signal.price <= 0:
            logger.warning(f"信号价格无效: {signal.price}")
            return False
        return True

    def _match_plan(self, signal: TradingSignal):
        """匹配计划"""
        if self.plan_matcher is None:
            # 无匹配器时返回默认计划
            return _DefaultPlan()
        return self.plan_matcher.match_signal(signal)

    def _to_routed(self, signal, plan, auto_execute: bool) -> object:
        """构造已路由信号（兼容 dict 和 object）"""
        if isinstance(plan, dict):
            plan_id = plan.get('id', 'default')
            sub_plan_id = plan.get('sub_plan_id')
        else:
            plan_id = getattr(plan, 'id', 'default')
            sub_plan_id = getattr(plan, 'sub_plan_id', None)

        routed = _RoutedSignalImpl(
            signal=signal,
            plan_id=plan_id,
            sub_plan_id=sub_plan_id,
            auto_execute=auto_execute,
        )
        self._history.append(routed)
        return routed

    def _enqueue(self, signal, plan) -> None:
        """加入审批队列"""
        if isinstance(plan, dict):
            plan_id = plan.get('id', 'default')
            user_id = plan.get('user_id', '')
        else:
            plan_id = getattr(plan, 'id', 'default')
            user_id = getattr(plan, 'user_id', '')

        ps = PendingSignal(
            id=str(uuid4()),
            signal=signal,
            matched_plan_id=plan_id,
            user_id=user_id,
        )
        self._pending[ps.id] = ps
        logger.info(
            f"信号进入审批队列: {ps.id}, "
            f"symbol={signal.symbol}, "
            f"action={signal.action}"
        )
        return None

    def _expire_old_signals(self) -> None:
        """过期旧信号"""
        for ps in self._pending.values():
            if ps.status == "pending" and ps.is_expired:
                ps.status = "expired"
                logger.info(f"信号自动过期: {ps.id}")

    @property
    def history(self) -> list:
        """已路由信号历史"""
        return list(self._history)


class _RoutedSignalImpl:
    """已路由信号实现"""

    def __init__(self, signal, plan_id, sub_plan_id=None, auto_execute=True):
        self.signal = signal
        self.plan_id = plan_id
        self.sub_plan_id = sub_plan_id
        self.auto_execute = auto_execute


class _DefaultPlan:
    """默认计划（无外部计划管理器时使用）"""

    def __init__(self):
        self.id = "default"
        self.user_id = ""
        self.current_equity = 100_000
        self.sub_plan_id = None
