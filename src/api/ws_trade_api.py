#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/ws_trade_api.py

"""
WebSocket 实时交易推送 API

主题：
- trade.signal: 交易信号（新增/审批/拒绝）
- trade.order: 订单状态变更
- trade.position: 持仓变动

消息格式：
{
    "type": "event",
    "topic": "trade.signal",
    "data": {...},
    "timestamp": "2026-07-05T12:00:00"
}
"""

from fastapi import WebSocket, WebSocketDisconnect, APIRouter
import asyncio
import json
from uuid import uuid4
from src.core.notification.realtime_hub import realtime_hub, EventTopic
from src.core.utils.logger import logger

router = APIRouter()


@router.websocket("/ws/trade")
async def websocket_trade_endpoint(websocket: WebSocket):
    """
    WebSocket 实时交易推送端点

    连接方式: ws://localhost:8000/api/v1/ws/trade

    客户端可发送的命令：
    - {"action": "subscribe", "topic": "trade.signal"}
    - {"action": "unsubscribe", "topic": "trade.signal"}
    - {"action": "subscribe", "topic": "trade.*"}  （订阅所有交易主题）
    """
    client_id = f"trade-{uuid4().hex[:8]}"
    await websocket.accept()
    await realtime_hub.register_client(client_id, websocket)
    logger.info(f"Trade WebSocket 客户端连接: {client_id}")

    # 自动订阅所有交易主题
    for topic in [EventTopic.TRADE_SIGNAL, EventTopic.TRADE_ORDER, EventTopic.TRADE_POSITION]:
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
        logger.info(f"Trade WebSocket 客户端断开: {client_id}")
    except Exception as e:
        logger.error(f"Trade WebSocket 异常 {client_id}: {e}")
    finally:
        await realtime_hub.unregister_client(client_id)
