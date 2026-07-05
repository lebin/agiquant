#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/realtime_hub.py

"""
实时事件中心 - WebSocket 推送基础

功能：
1. 异步发布-订阅模式
2. 多主题路由（trade/monitor/risk）
3. 自动清理断开的客户端

设计原则：
- 单例模式，全局唯一
- 异步推送，不阻塞主流程
- 支持通配符订阅
"""

import asyncio
import json
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Set, Callable, Any, Optional, List
from datetime import datetime
from src.core.utils.logger import logger


class EventTopic(str, Enum):
    """事件主题"""
    TRADE_SIGNAL = "trade.signal"          # 交易信号
    TRADE_ORDER = "trade.order"            # 订单状态
    TRADE_POSITION = "trade.position"      # 持仓变动
    RISK_CIRCUIT_BREAKER = "risk.circuit_breaker"  # 熔断事件
    RISK_ALERT = "risk.alert"              # 风控告警
    RISK_DASHBOARD = "risk.dashboard"      # 仪表盘数据
    MONITOR_STRATEGY = "monitor.strategy"  # 策略状态
    MONITOR_SYSTEM = "monitor.system"      # 系统状态
    NOTIFICATION = "notification"          # 通知消息


@dataclass
class RealtimeEvent:
    """实时事件"""
    topic: str
    data: Any
    timestamp: datetime = field(default_factory=datetime.now)
    user_id: Optional[str] = None  # 用户隔离

    def to_dict(self) -> dict:
        return {
            "type": "event",
            "topic": self.topic,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
        }


class RealtimeHub:
    """实时事件中心（单例）

    使用方式：
        hub = realtime_hub
        hub.publish(EventTopic.TRADE_SIGNAL, {"symbol": "rb2501", "action": "buy"})
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        # {topic: {websocket_id: websocket}}
        self._subscribers: Dict[str, Dict[str, Any]] = {}
        # {websocket_id: set of topics}
        self._client_topics: Dict[str, Set[str]] = {}
        # {websocket_id: websocket}
        self._clients: Dict[str, Any] = {}
        # {topic: [callback]}
        self._callbacks: Dict[str, List[Callable]] = {}
        self._lock = asyncio.Lock()

    async def register_client(self, client_id: str, websocket: Any):
        """注册 WebSocket 客户端"""
        async with self._lock:
            self._clients[client_id] = websocket
            self._client_topics[client_id] = set()
            logger.debug(f"RealtimeHub: 客户端注册 {client_id}")

    async def unregister_client(self, client_id: str):
        """注销 WebSocket 客户端"""
        async with self._lock:
            # 从所有主题中移除
            topics = self._client_topics.pop(client_id, set())
            for topic in topics:
                if topic in self._subscribers:
                    self._subscribers[topic].pop(client_id, None)
                    if not self._subscribers[topic]:
                        del self._subscribers[topic]
            self._clients.pop(client_id, None)
            logger.debug(f"RealtimeHub: 客户端注销 {client_id}, 清理 {len(topics)} 个主题")

    async def subscribe(self, client_id: str, topic: str):
        """订阅主题"""
        async with self._lock:
            if topic not in self._subscribers:
                self._subscribers[topic] = {}
            self._subscribers[topic][client_id] = self._clients.get(client_id)
            if client_id in self._client_topics:
                self._client_topics[client_id].add(topic)
            logger.debug(f"RealtimeHub: {client_id} 订阅 {topic}")

    async def unsubscribe(self, client_id: str, topic: str):
        """取消订阅"""
        async with self._lock:
            if topic in self._subscribers:
                self._subscribers[topic].pop(client_id, None)
                if not self._subscribers[topic]:
                    del self._subscribers[topic]
            if client_id in self._client_topics:
                self._client_topics[client_id].discard(topic)

    def on(self, topic: str, callback: Callable):
        """注册回调（用于内部模块间通信）"""
        if topic not in self._callbacks:
            self._callbacks[topic] = []
        self._callbacks[topic].append(callback)

    async def publish(self, topic: str, data: Any, user_id: Optional[str] = None):
        """发布事件到指定主题

        Args:
            topic: 主题名，支持通配符匹配（如 trade.* 匹配 trade.signal）
            data: 事件数据（会被 JSON 序列化）
            user_id: 可选，仅推送给指定用户
        """
        event = RealtimeEvent(topic=topic, data=data, user_id=user_id)

        # 触发内部回调
        if topic in self._callbacks:
            for cb in self._callbacks[topic]:
                try:
                    if asyncio.iscoroutinefunction(cb):
                        await cb(event)
                    else:
                        cb(event)
                except Exception as e:
                    logger.error(f"RealtimeHub 回调异常 {topic}: {e}")

        # 推送给 WebSocket 客户端
        message = json.dumps(event.to_dict(), ensure_ascii=False, default=str)
        disconnected = []

        # 精确匹配 + 通配符匹配
        matched_topics = set()
        for sub_topic in list(self._subscribers.keys()):
            if sub_topic == topic or self._topic_matches(sub_topic, topic):
                matched_topics.add(sub_topic)

        for sub_topic in matched_topics:
            for client_id, ws in list(self._subscribers[sub_topic].items()):
                if user_id and getattr(ws, '_user_id', None) != user_id:
                    continue
                try:
                    await ws.send_text(message)
                except Exception:
                    disconnected.append((client_id, sub_topic))

        # 清理断开的连接
        for client_id, sub_topic in disconnected:
            if sub_topic in self._subscribers:
                self._subscribers[sub_topic].pop(client_id, None)

    def _topic_matches(self, pattern: str, topic: str) -> bool:
        """主题通配符匹配（支持 * 和 **）"""
        if pattern == topic:
            return True
        if pattern.endswith(".*"):
            prefix = pattern[:-2]
            return topic.startswith(prefix + ".") or topic == prefix
        if pattern.endswith(".**"):
            prefix = pattern[:-3]
            return topic.startswith(prefix)
        return False

    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "total_clients": len(self._clients),
            "total_subscriptions": sum(len(s) for s in self._subscribers.values()),
            "topics": {t: len(s) for t, s in self._subscribers.items()},
        }


# 全局单例
realtime_hub = RealtimeHub()
