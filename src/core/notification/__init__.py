#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/__init__.py

"""
通知模块

功能：
1. 统一消息通知网关
2. 多渠道支持（站内/企微/钉钉/邮件/短信）
3. 事件驱动自动触发

设计原则：
- 适配器模式支持多渠道
- 异步发送不阻塞主流程
- 支持用户级渠道配置
"""

from .base_notifier import BaseNotifier
from .notification_gateway import NotificationGateway, notification_gateway
from .event_listener import NotificationEventListener

__all__ = [
    'BaseNotifier',
    'NotificationGateway',
    'notification_gateway',
    'NotificationEventListener',
]