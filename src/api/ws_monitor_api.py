#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/ws_monitor_api.py

"""
WebSocket 实时监控推送 API

主题：
- risk.circuit_breaker: 熔断状态变更
- risk.alert: 风控告警
- risk.dashboard: 仪表盘数据更新
- monitor.strategy: 策略状态变更
- monitor.system: 系统状态
- notification: 通知消息

支持通配符订阅：
- risk.*: 所有风控相关事件
- monitor.*: 所有监控相关事件
"""

from fastapi import WebSocket, WebSocketDisconnect, APIRouter
import asyncio
import json
from uuid import uuid4
from src.core.notification.realtime_hub import realtime_hub, EventTopic
from src.core.utils.logger import logger

router = APIRouter()


@router.websocket("/ws/monitor")
async def websocket_monitor_endpoint(websocket: WebSocket):
    """
    WebSocket 实时监控推送端点

    连接方式: ws://localhost:8000/api/v1/ws/monitor

    客户端可发送的命令：
    - {"action": "subscribe", "topic": "risk.circuit_breaker"}
    - {"action": "subscribe", "topic": "risk.*"}
    - {"action": "unsubscribe", "topic": "monitor.strategy"}
    - {"action": "ping"}
    """
    client_id = f"monitor-{uuid4().hex[:8]}"
    await websocket.accept()
    await realtime_hub.register_client(client_id, websocket)
    logger.info(f"Monitor WebSocket 客户端连接: {client_id}")

    # 自动订阅所有监控主题
    default_topics = [
        EventTopic.RISK_CIRCUIT_BREAKER,
        EventTopic.RISK_ALERT,
        EventTopic.RISK_DASHBOARD,
        EventTopic.MONITOR_STRATEGY,
        EventTopic.MONITOR_SYSTEM,
        EventTopic.NOTIFICATION,
    ]
    for topic in default_topics:
        await realtime_hub.subscribe(client_id, topic)

    try:
        while True:
            try:
                raw = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                try:
                    msg = json.loads(raw)
                    action = msg.get("action")
                    topic = msg.get("topic", "")

                    if action == "subscribe":
                        await realtime_hub.subscribe(client_id, topic)
                        await websocket.send_text(json.dumps({
                            "type": "subscribed", "topic": topic
                        }))
                    elif action == "unsubscribe":
                        await realtime_hub.unsubscribe(client_id, topic)
                        await websocket.send_text(json.dumps({
                            "type": "unsubscribed", "topic": topic
                        }))
                    elif action == "ping":
                        await websocket.send_text(json.dumps({"type": "pong"}))
                except json.JSONDecodeError:
                    pass
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "heartbeat"}))

    except WebSocketDisconnect:
        logger.info(f"Monitor WebSocket 客户端断开: {client_id}")
    except Exception as e:
        logger.error(f"Monitor WebSocket 异常 {client_id}: {e}")
    finally:
        await realtime_hub.unregister_client(client_id)
