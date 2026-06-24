#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/event_listener.py

"""
事件监听器 - 自动触发通知

功能：
1. 监听系统事件
2. 自动触发相应通知
3. 异步执行不阻塞主流程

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
from src.core.utils.logger import logger


class NotificationEventListener:
    """通知事件监听器"""

    @staticmethod
    def on_order_filled(order_data: Dict[str, Any]):
        """订单成交 → 发送通知"""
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

    @staticmethod
    def on_order_cancelled(order_data: Dict[str, Any]):
        """订单撤销 → 发送通知"""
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

    @staticmethod
    def on_risk_triggered(rule_data: Dict[str, Any]):
        """风控触发 → 发送通知"""
        user_id = rule_data.get('user_id')
        if not user_id:
            return

        rule_name = rule_data.get('name', '')
        rule_type = rule_data.get('rule_type', '')
        level = rule_data.get('level', 'warning')

        title = f"🚨 风控触发: {rule_name}"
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

    @staticmethod
    def on_strategy_started(strategy_data: Dict[str, Any]):
        """策略启动 → 发送通知"""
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

    @staticmethod
    def on_strategy_stopped(strategy_data: Dict[str, Any]):
        """策略停止 → 发送通知"""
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

    @staticmethod
    def on_system_alert(alert_data: Dict[str, Any]):
        """系统告警 → 发送通知"""
        user_id = alert_data.get('user_id')
        if not user_id:
            return

        title = f"⚠️ 系统告警: {alert_data.get('title', '')}"
        content = alert_data.get('content', '')

        asyncio.create_task(
            notification_gateway.send(
                user_id=user_id,
                type='system',
                title=title,
                content=content
            )
        )