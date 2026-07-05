#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/event_listener.py

"""
事件监听器 - 自动触发通知 + 实时推送

功能：
1. 监听系统事件
2. 自动触发相应通知（持久化）
3. 实时推送到 WebSocket 客户端
4. 异步执行不阻塞主流程

支持的事件：
- 订单成交 (trade_filled)
- 订单撤销 (trade_cancelled)
- 风控触发 (risk_triggered)
- 策略启动 (strategy_started)
- 策略停止 (strategy_stopped)
- 系统告警 (system_alert)
"""

import asyncio
from typing import Dict, Any
from src.core.notification.notification_gateway import notification_gateway
from src.core.notification.realtime_hub import realtime_hub, EventTopic
from src.core.utils.logger import logger


class NotificationEventListener:
    """通知事件监听器"""

    @staticmethod
    def on_order_filled(order_data: Dict[str, Any]):
        """订单成交 → 通知 + 实时推送"""
        user_id = order_data.get('user_id')
        if not user_id:
            return

        symbol = order_data.get('symbol', '')
        side = order_data.get('side', '')
        quantity = order_data.get('quantity', 0)
        price = order_data.get('price', 0)

        title = f"订单已成交: {symbol}"
        content = f"方向: {side}\n数量: {quantity}\n价格: {price}"

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='trade',
                title=title,
                content=content,
                link=f"/orders/{order_data.get('id')}"
            )
        )

        # 实时推送到 WebSocket
        asyncio.create_task(realtime_hub.publish(
            EventTopic.TRADE_ORDER,
            {"event": "filled", **order_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_order_cancelled(order_data: Dict[str, Any]):
        """订单撤销 → 通知 + 实时推送"""
        user_id = order_data.get('user_id')
        if not user_id:
            return

        symbol = order_data.get('symbol', '')

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='trade',
                title=f"订单已撤销: {symbol}",
                content=f"订单号: {order_data.get('order_id')}",
                link=f"/orders/{order_data.get('id')}"
            )
        )

        asyncio.create_task(realtime_hub.publish(
            EventTopic.TRADE_ORDER,
            {"event": "cancelled", **order_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_risk_triggered(rule_data: Dict[str, Any]):
        """风控触发 → 通知 + 实时推送"""
        user_id = rule_data.get('user_id')
        if not user_id:
            return

        rule_name = rule_data.get('name', '')
        rule_type = rule_data.get('rule_type', '')
        level = rule_data.get('level', 'warning')

        title = f"风控触发: {rule_name}"
        content = f"类型: {rule_type}\n级别: {level}"

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='risk',
                title=title,
                content=content,
                link="/risk"
            )
        )

        asyncio.create_task(realtime_hub.publish(
            EventTopic.RISK_ALERT,
            {"event": "triggered", **rule_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_circuit_breaker_changed(cb_data: Dict[str, Any]):
        """熔断状态变更 → 实时推送"""
        user_id = cb_data.get('user_id')
        asyncio.create_task(realtime_hub.publish(
            EventTopic.RISK_CIRCUIT_BREAKER,
            cb_data,
            user_id=user_id,
        ))

    @staticmethod
    def on_strategy_started(strategy_data: Dict[str, Any]):
        """策略启动 → 通知 + 实时推送"""
        user_id = strategy_data.get('user_id')
        if not user_id:
            return

        strategy_name = strategy_data.get('name', '')

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='strategy',
                title=f"策略已启动: {strategy_name}",
                content=f"策略ID: {strategy_data.get('id')}",
                link=f"/strategy/instances/{strategy_data.get('id')}"
            )
        )

        asyncio.create_task(realtime_hub.publish(
            EventTopic.MONITOR_STRATEGY,
            {"event": "started", **strategy_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_strategy_stopped(strategy_data: Dict[str, Any]):
        """策略停止 → 通知 + 实时推送"""
        user_id = strategy_data.get('user_id')
        if not user_id:
            return

        strategy_name = strategy_data.get('name', '')

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='strategy',
                title=f"策略已停止: {strategy_name}",
                content=f"策略ID: {strategy_data.get('id')}",
                link=f"/strategy/instances/{strategy_data.get('id')}"
            )
        )

        asyncio.create_task(realtime_hub.publish(
            EventTopic.MONITOR_STRATEGY,
            {"event": "stopped", **strategy_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_system_alert(alert_data: Dict[str, Any]):
        """系统告警 → 通知 + 实时推送"""
        user_id = alert_data.get('user_id')
        if not user_id:
            return

        title = f"系统告警: {alert_data.get('title', '')}"
        content = alert_data.get('content', '')

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='system',
                title=title,
                content=content
            )
        )

        asyncio.create_task(realtime_hub.publish(
            EventTopic.MONITOR_SYSTEM,
            {"event": "alert", **alert_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_signal_new(signal_data: Dict[str, Any]):
        """新信号产生 → 实时推送"""
        user_id = signal_data.get('user_id')
        asyncio.create_task(realtime_hub.publish(
            EventTopic.TRADE_SIGNAL,
            {"event": "new", **signal_data},
            user_id=user_id,
        ))

    @staticmethod
    def on_signal_status_changed(signal_data: Dict[str, Any]):
        """信号状态变更 → 实时推送"""
        user_id = signal_data.get('user_id')
        asyncio.create_task(realtime_hub.publish(
            EventTopic.TRADE_SIGNAL,
            {"event": "status_changed", **signal_data},
            user_id=user_id,
        ))
