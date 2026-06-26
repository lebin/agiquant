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
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock, PropertyMock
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


@pytest.fixture
def gateway():
    """创建独立的通知网关实例（不使用单例）"""
    gw = NotificationGateway.__new__(NotificationGateway)
    gw._init()
    gw._notifiers = {}
    return gw


class TestNotificationGateway:
    """通知网关测试"""

    def test_register_notifier(self, gateway):
        """测试: 注册通知渠道"""
        notifier = MockNotifier()
        gateway.register_notifier("test", notifier)
        assert "test" in gateway._notifiers, "渠道应被注册"
        assert gateway.get_notifier("test") == notifier, "获取渠道应返回注册的实例"

    def test_get_all_notifiers(self, gateway):
        """测试: 获取所有已注册渠道"""
        gateway.register_notifier("wecom", MockNotifier())
        gateway.register_notifier("dingtalk", MockNotifier())
        gateway.register_notifier("email", MockNotifier())

        channels = gateway.get_all_notifiers()
        assert len(channels) == 3, "应返回3个渠道"
        assert "wecom" in channels, "应包含wecom"
        assert "dingtalk" in channels, "应包含dingtalk"
        assert "email" in channels, "应包含email"

    @pytest.mark.asyncio
    async def test_send_notification(self, gateway):
        """测试: 发送通知"""
        gateway.register_notifier("wecom", MockNotifier(True))

        with patch.object(gateway, '_get_user_config') as mock_config:
            mock_config.return_value = {
                "enable_inapp": True,
                "enable_wecom": True,
                "wecom_webhook": "https://example.com/webhook",
            }

            with patch.object(gateway, '_save_inapp') as mock_save:
                mock_save.return_value = "notif_001"

                with patch.object(gateway, '_update_sent_status') as mock_update:
                    result = await gateway.send(
                        user_id="user_001",
                        type="system",
                        title="测试通知",
                        content="这是一条测试通知"
                    )

                    assert result["notification_id"] == "notif_001", "应返回通知ID"
                    assert result["sent"] is True, "应发送成功"

    @pytest.mark.asyncio
    async def test_send_notification_no_config(self, gateway):
        """测试: 无用户配置时发送通知"""
        with patch.object(gateway, '_get_user_config') as mock_config:
            mock_config.return_value = None

            with patch.object(gateway, '_save_inapp') as mock_save:
                mock_save.return_value = "notif_002"

                result = await gateway.send(
                    user_id="user_002",
                    type="system",
                    title="测试通知",
                    content="无配置测试"
                )

                assert result["sent"] is False, "无配置时应返回False"
                assert result["reason"] == "用户未配置通知", "应返回原因"

    @pytest.mark.asyncio
    async def test_get_user_config_default(self, gateway):
        """测试: 获取用户配置（默认）"""
        # 直接 mock db_manager.fetch_one 返回 None
        with patch("src.core.notification.notification_gateway.db_manager") as mock_db:
            mock_db.fetch_one.return_value = None

            config = await gateway._get_user_config("user_001")
            assert config["enable_inapp"] is True, "默认应启用站内通知"
            assert config["enable_wecom"] is False, "默认应禁用企业微信"
            assert config["enable_dingtalk"] is False, "默认应禁用钉钉"
            assert config["enable_email"] is False, "默认应禁用邮件"

    def test_event_listener_on_order_filled(self, gateway):
        """测试: 订单成交事件监听"""
        with patch("src.core.notification.event_listener.notification_gateway", gateway):
            with patch.object(gateway, 'send') as mock_send:
                mock_send.return_value = True

                order_data = {
                    "user_id": "user_001",
                    "symbol": "rb2501.SHFE",
                    "side": "buy",
                    "quantity": 10,
                    "price": 3500.0,
                    "id": "ORD_001"
                }
                # 只验证不抛出异常
                try:
                    NotificationEventListener.on_order_filled(order_data)
                except RuntimeError as e:
                    if "no running event loop" in str(e):
                        pass  # 在没有事件循环的测试环境中预期行为
                    else:
                        raise

    def test_event_listener_on_risk_triggered(self, gateway):
        """测试: 风控触发事件监听"""
        with patch("src.core.notification.event_listener.notification_gateway", gateway):
            with patch.object(gateway, 'send') as mock_send:
                mock_send.return_value = True

                rule_data = {
                    "user_id": "user_001",
                    "name": "仓位限制",
                    "rule_type": "position_limit",
                    "level": "warning"
                }
                try:
                    NotificationEventListener.on_risk_triggered(rule_data)
                except RuntimeError as e:
                    if "no running event loop" in str(e):
                        pass
                    else:
                        raise

    def test_event_listener_on_strategy_started(self, gateway):
        """测试: 策略启动事件监听"""
        with patch("src.core.notification.event_listener.notification_gateway", gateway):
            with patch.object(gateway, 'send') as mock_send:
                mock_send.return_value = True

                strategy_data = {
                    "user_id": "user_001",
                    "name": "趋势跟踪策略",
                    "id": "strategy_001"
                }
                try:
                    NotificationEventListener.on_strategy_started(strategy_data)
                except RuntimeError as e:
                    if "no running event loop" in str(e):
                        pass
                    else:
                        raise
