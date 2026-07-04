#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
极端事件处理

白皮书第十一章：
- 11.1 大幅跳空/跌停穿仓预案
- 11.2 本地网络/程序崩溃的防呆机制
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from src.core.utils.logger import logger


class ExtremeEventType(str, Enum):
    GAP_DOWN_LIMIT = "gap_down_limit"      # 跳空跌停
    GAP_UP_LIMIT = "gap_up_limit"          # 跳空涨停
    NETWORK_DOWN = "network_down"          # 网络中断
    SYSTEM_CRASH = "system_crash"          # 程序崩溃


@dataclass
class ExtremeEventResult:
    """极端事件处理结果"""
    event_type: ExtremeEventType
    action: str
    message: str
    requires_manual_intervention: bool = False


class ExtremeEventHandler:
    """极端事件处理器"""

    def __init__(self):
        self._network_down = False
        self._pending_orders_frozen = False

    def handle_gap_limit(
        self, symbol: str, direction: str, current_price: float,
        stop_loss_price: float, is_limit_down: bool
    ) -> ExtremeEventResult:
        """处理跌停/涨停穿仓

        白皮书11.1节：
        - 跌停封死时继续监控封单，拒绝执行止损平仓
        - 等待开板后第一时间以最新市价强制平仓
        - 绝对禁止抄底或加仓摊平
        """
        if is_limit_down and current_price <= stop_loss_price:
            logger.warning(f"跌停穿仓: {symbol}, 当前价={current_price}, 止损价={stop_loss_price}")
            return ExtremeEventResult(
                event_type=ExtremeEventType.GAP_DOWN_LIMIT,
                action="HOLD_STOP_LOSS_ORDER",
                message=f"{symbol}跌停封死，止损单挂单排队中，等待开板",
                requires_manual_intervention=False,
            )
        return ExtremeEventResult(
            event_type=ExtremeEventType.GAP_DOWN_LIMIT,
            action="NONE",
            message="未触发跌停穿仓",
        )

    def handle_network_down(self) -> ExtremeEventResult:
        """处理网络中断

        白皮书11.2节：
        - 止损单必须直挂券商柜台，本地断网不影响
        - 断网期间自动冻结后续开仓请求
        """
        self._network_down = True
        self._pending_orders_frozen = True
        logger.warning("网络中断，冻结开仓请求")
        return ExtremeEventResult(
            event_type=ExtremeEventType.NETWORK_DOWN,
            action="FREEZE_ORDERS",
            message="网络中断，所有开仓请求已冻结，柜台止损单继续有效",
            requires_manual_intervention=False,
        )

    def handle_system_crash(self) -> ExtremeEventResult:
        """处理程序崩溃"""
        self._pending_orders_frozen = True
        logger.error("程序崩溃，冻结开仓请求")
        return ExtremeEventResult(
            event_type=ExtremeEventType.SYSTEM_CRASH,
            action="FREEZE_ORDERS",
            message="程序异常，所有开仓请求已冻结",
            requires_manual_intervention=True,
        )

    def is_frozen(self) -> bool:
        """检查是否处于冻结状态"""
        return self._network_down or self._pending_orders_frozen

    def unfreeze(self):
        """解除冻结"""
        self._network_down = False
        self._pending_orders_frozen = False
        logger.info("冻结状态已解除")
