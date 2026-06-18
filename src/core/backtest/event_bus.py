#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/event_bus.py

from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Callable, Any, Optional
from datetime import datetime


class EventType(str, Enum):
    """事件类型"""
    BAR = "bar"
    ORDER = "order"
    FILL = "fill"
    POSITION = "position"
    SIGNAL = "signal"
    TIME = "time"


@dataclass
class Event:
    """事件对象"""
    type: EventType
    data: Any = None
    timestamp: datetime = field(default_factory=datetime.now)
    source: Optional[str] = None


class EventBus:
    """事件总线"""

    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._event_queue: List[Event] = []

    def subscribe(self, event_type: EventType, callback: Callable) -> None:
        """订阅事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    def unsubscribe(self, event_type: EventType, callback: Callable) -> None:
        """取消订阅"""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [cb for cb in self._subscribers[event_type] if cb != callback]

    def publish(self, event: Event) -> None:
        """发布事件（立即处理）"""
        if event.type in self._subscribers:
            for callback in self._subscribers[event.type]:
                try:
                    callback(event)
                except Exception as e:
                    print(f"事件处理器异常: {e}")

    def queue(self, event: Event) -> None:
        """将事件加入队列（延迟处理）"""
        self._event_queue.append(event)

    def process_queue(self) -> None:
        """处理队列中的所有事件"""
        while self._event_queue:
            event = self._event_queue.pop(0)
            self.publish(event)