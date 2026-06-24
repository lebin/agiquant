#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/notification/notification_gateway.py

"""
通知网关（统一入口）

功能：
1. 管理所有通知渠道
2. 根据用户配置路由通知
3. 并行发送多渠道
4. 记录发送结果

设计原则：
- 单例模式全局唯一
- 异步并行发送
- 自动记录通知历史
"""

import asyncio
import uuid
from typing import Dict, List, Optional
from datetime import datetime
from src.core.storage.database import db_manager
from src.core.notification.base_notifier import BaseNotifier
from src.core.utils.logger import logger
from sqlalchemy import text


class NotificationGateway:
    """通知网关（单例模式）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        """初始化通知网关"""
        self._notifiers: Dict[str, BaseNotifier] = {}
        self._initialized = False

    def register_notifier(self, name: str, notifier: BaseNotifier):
        """注册通知渠道"""
        self._notifiers[name] = notifier
        logger.info(f"通知渠道已注册: {name}")

    def get_notifier(self, name: str) -> Optional[BaseNotifier]:
        """获取通知渠道"""
        return self._notifiers.get(name)

    def get_all_notifiers(self) -> List[str]:
        """获取所有已注册渠道名称"""
        return list(self._notifiers.keys())

    async def send(self, user_id: str, type: str, title: str, content: str,
                   link: str = None, channels: List[str] = None) -> Dict:
        """
        发送通知

        Args:
            user_id: 用户ID
            type: 通知类型 (system/trade/risk/strategy/report)
            title: 标题
            content: 内容
            link: 跳转链接
            channels: 指定渠道（None则使用用户配置）

        Returns:
            发送结果
        """
        # 1. 保存站内通知
        notification_id = await self._save_inapp(user_id, type, title, content, link)

        # 2. 获取用户通知配置
        config = await self._get_user_config(user_id)
        if not config:
            return {'notification_id': notification_id, 'sent': False, 'reason': '用户未配置通知'}

        # 3. 确定发送渠道
        if channels is None:
            channels = self._get_enabled_channels(config)

        if not channels:
            return {'notification_id': notification_id, 'sent': False, 'reason': '无可用渠道'}

        # 4. 并行发送
        results = {}
        tasks = []

        for channel in channels:
            notifier = self._notifiers.get(channel)
            if not notifier:
                continue

            receiver = self._get_receiver(channel, config)
            if not receiver:
                continue

            task = notifier.send(title, content, receiver)
            tasks.append((channel, task))

        if not tasks:
            return {'notification_id': notification_id, 'sent': False, 'reason': '无有效渠道'}

        # 执行发送
        for channel, task in tasks:
            try:
                result = await task
                results[channel] = {'success': result}
            except Exception as e:
                results[channel] = {'success': False, 'error': str(e)}

        # 5. 更新发送状态
        sent_count = sum(1 for r in results.values() if r.get('success'))
        await self._update_sent_status(notification_id, sent_count > 0)

        logger.info(f"通知发送完成: {notification_id}, 成功 {sent_count}/{len(tasks)} 渠道")
        return {
            'notification_id': notification_id,
            'sent': sent_count > 0,
            'results': results
        }

    async def _save_inapp(self, user_id: str, type: str, title: str,
                          content: str, link: str) -> str:
        """保存站内通知"""
        notification_id = str(uuid.uuid4())

        db_manager.execute(text("""
            INSERT INTO notifications
            (id, user_id, type, channel, title, content, link, is_sent, created_at)
            VALUES
            (:id, :user_id, :type, 'inapp', :title, :content, :link, FALSE, :created_at)
        """), {
            'id': notification_id,
            'user_id': user_id,
            'type': type,
            'title': title,
            'content': content,
            'link': link,
            'created_at': datetime.now()
        })

        return notification_id

    async def _get_user_config(self, user_id: str) -> Optional[Dict]:
        """获取用户通知配置"""
        row = db_manager.fetch_one(text("""
            SELECT * FROM notification_configs WHERE user_id = :user_id
        """), {'user_id': user_id})

        if not row:
            # 返回默认配置
            return {
                'enable_inapp': True,
                'enable_wecom': False,
                'enable_dingtalk': False,
                'enable_email': False,
                'enable_sms': False,
                'wecom_webhook': None,
                'dingtalk_webhook': None,
                'email_address': None,
                'phone_number': None
            }

        return dict(row)

    def _get_enabled_channels(self, config: Dict) -> List[str]:
        """获取已启用的渠道列表"""
        channels = []
        if config.get('enable_inapp'):
            channels.append('inapp')
        if config.get('enable_wecom') and config.get('wecom_webhook'):
            channels.append('wecom')
        if config.get('enable_dingtalk') and config.get('dingtalk_webhook'):
            channels.append('dingtalk')
        if config.get('enable_email') and config.get('email_address'):
            channels.append('email')
        if config.get('enable_sms') and config.get('phone_number'):
            channels.append('sms')
        return channels

    def _get_receiver(self, channel: str, config: Dict) -> Optional[Dict]:
        """获取接收者信息"""
        if channel == 'wecom':
            return {'webhook': config.get('wecom_webhook')}
        elif channel == 'dingtalk':
            return {'webhook': config.get('dingtalk_webhook')}
        elif channel == 'email':
            return {'address': config.get('email_address')}
        elif channel == 'sms':
            return {'phone': config.get('phone_number')}
        return None

    async def _update_sent_status(self, notification_id: str, sent: bool):
        """更新发送状态"""
        db_manager.execute(text("""
            UPDATE notifications
            SET is_sent = :sent, sent_at = :sent_at
            WHERE id = :id
        """), {
            'id': notification_id,
            'sent': sent,
            'sent_at': datetime.now()
        })


# 全局单例
notification_gateway = NotificationGateway()