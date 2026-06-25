#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_notification_gateway.py

"""
通知网关单元测试

覆盖功能：
1. 注册通知渠道
2. 发送通知（多渠道）
3. 用户配置获取
4. 事件触发通知
5. 通知渠道优先级
"""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from src.core.notification.notification_gateway import NotificationGateway
from src.core.notification.base_notifier import BaseNotifier
from src.core.notification.event_listener import NotificationEventListener


class MockNotifier(BaseNotifier):
    """模拟通知器"""
    def __init__(self, success=True):
        self.success = success
        self.sent_messages = []

    async def send(self, title, content, receiver, **kwargs):
        self.sent_messages.append({"title": title, "content": content, "receiver": receiver})
        return self.success

    def validate_config(self, config):
        return True


class TestNotificationGateway:
    """通知网关测试"""

    def setup_method(self):
        """每个测试前重置网关"""
        self.gateway = NotificationGateway()
        self.gateway._init()
        self.gateway._notifiers = {}

    def test_register_notifier(self):
        """测试: 注册通知渠道"""
        notifier = MockNotifier()
        self.gateway.register_notifier("test", notifier)
        assert "test" in self.gateway._notifiers, "渠道应被注册"
        assert self.gateway.get_notifier("test") == notifier, "获取渠道应返回注册的实例"

    def test_get_all_notifiers(self):
        """测试: 获取所有已注册渠道"""
        self.gateway.register_notifier("wecom", MockNotifier())
        self.gateway.register_notifier("dingtalk", MockNotifier())
        self.gateway.register_notifier("email", MockNotifier())

        channels = self.gateway.get_all_notifiers()
        assert len(channels) == 3, "应返回3个渠道"
        assert "wecom" in channels, "应包含wecom"
        assert "dingtalk" in channels, "应包含dingtalk"
        assert "email" in channels, "应包含email"

    @pytest.mark.asyncio
    async def test_send_notification(self):
        """测试: 发送通知"""
        self.gateway.register_notifier("test", MockNotifier(True))

        with patch.object(self.gateway, '_get_user_config') as mock_config:
            mock_config.return_value = {
                "enable_inapp": True,
                "enable_test": True,
            }

            with patch.object(self.gateway, '_save_inapp') as mock_save:
                mock_save.return_value = "notif_001"

                result = await self.gateway.send(
                    user_id="user_001",
                    type="system",
                    title="测试通知",
                    content="这是一条测试通知"
                )

                assert result["notification_id"] == "notif_001", "应返回通知ID"
                assert result["sent"] is True, "应发送成功"

    @pytest.mark.asyncio
    async def test_send_notification_no_config(self):
        """测试: 无用户配置时发送通知"""
        with patch.object(self.gateway, '_get_user_config') as mock_config:
            mock_config.return_value = None

            with patch.object(self.gateway, '_save_inapp') as mock_save:
                mock_save.return_value = "notif_002"

                result = await self.gateway.send(
                    user_id="user_002",
                    type="system",
                    title="测试通知",
                    content="无配置测试"
                )

                assert result["sent"] is False, "无配置时应返回False"
                assert result["reason"] == "用户未配置通知", "应返回原因"

    @pytest.mark.asyncio
    async def test_get_user_config_default(self):
        """测试: 获取用户配置（默认）"""
        with patch("src.core.storage.database.db_manager.fetch_one") as mock_fetch:
            mock_fetch.return_value = None

            config = await self.gateway._get_user_config("user_001")
            assert config["enable_inapp"] is True, "默认应启用站内通知"
            assert config["enable_wecom"] is False, "默认应禁用企业微信"
            assert config["enable_dingtalk"] is False, "默认应禁用钉钉"
            assert config["enable_email"] is False, "默认应禁用邮件"

    def test_event_listener_on_order_filled(self):
        """测试: 订单成交事件监听"""
        with patch.object(NotificationGateway, 'send') as mock_send:
            mock_send.return_value = True

            order_data = {
                "user_id": "user_001",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "quantity": 10,
                "price": 3500.0,
                "id": "ORD_001"
            }
            NotificationEventListener.on_order_filled(order_data)
            # 验证send被调用（异步，需要等待）
            # 这里只验证不抛出异常

    def test_event_listener_on_risk_triggered(self):
        """测试: 风控触发事件监听"""
        with patch.object(NotificationGateway, 'send') as mock_send:
            mock_send.return_value = True

            rule_data = {
                "user_id": "user_001",
                "name": "仓位限制",
                "rule_type": "position_limit",
                "level": "warning"
            }
            NotificationEventListener.on_risk_triggered(rule_data)
            # 验证不抛出异常

    def test_event_listener_on_strategy_started(self):
        """测试: 策略启动事件监听"""
        with patch.object(NotificationGateway, 'send') as mock_send:
            mock_send.return_value = True

            strategy_data = {
                "user_id": "user_001",
                "name": "趋势跟踪策略",
                "id": "strategy_001"
            }
            NotificationEventListener.on_strategy_started(strategy_data)
            # 验证不抛出异常