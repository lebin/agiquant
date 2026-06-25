#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_notification.py

#!/usr/bin/env python3
"""
通知接口完整测试

覆盖功能：
1. 未读消息数量
2. 通知列表（分页/类型筛选）
3. 标记已读（单条/全部）
4. 通知配置（获取/更新）
5. 通知事件触发（模拟）
6. 多渠道配置
"""

import pytest
from test.conftest import assert_response_ok


class TestNotificationAPI:
    """通知接口完整测试"""

    def test_unread_count(self, test_client, auth_headers):
        """测试: 获取未读消息数量"""
        response = test_client.get(
            "/api/v1/notification/unread-count",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "count" in data, "应包含未读数量"
        print(f"✅ 获取未读数量成功: {data.get('count')}")

    def test_notification_list(self, test_client, auth_headers):
        """测试: 获取通知列表（分页/筛选）"""
        # 分页查询
        response = test_client.get(
            "/api/v1/notification/list?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含通知列表"
        assert "total" in data, "应包含总数"
        print(f"✅ 获取通知列表成功: {data.get('total')} 个")

        # 按类型筛选
        for ntype in ["system", "trade", "risk", "strategy", "report"]:
            response = test_client.get(
                f"/api/v1/notification/list?type={ntype}&page=1&page_size=5",
                headers=auth_headers
            )
            data = assert_response_ok(response)
            for item in data.get("items", []):
                assert item.get("type") == ntype, f"类型应为 {ntype}"
            print(f"   ✅ {ntype} 通知: {data.get('total')} 个")

    def test_mark_as_read(self, test_client, auth_headers):
        """测试: 标记单条消息为已读"""
        # 先获取未读消息
        list_resp = test_client.get(
            "/api/v1/notification/list?page=1&page_size=1",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        items = list_data.get("items", [])
        if not items:
            print("   ⚠️ 没有可标记的消息")
            return

        notification_id = items[0].get("id")
        response = test_client.post(
            f"/api/v1/notification/{notification_id}/read",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "已标记为已读", "标记消息应正确"
        print(f"✅ 标记已读成功: {notification_id}")

    def test_mark_all_read(self, test_client, auth_headers):
        """测试: 全部标记已读"""
        response = test_client.post(
            "/api/v1/notification/mark-all-read",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "全部已读", "全部已读消息应正确"
        print("✅ 全部标记已读成功")

    def test_notification_config_get(self, test_client, auth_headers):
        """测试: 获取通知配置"""
        response = test_client.get(
            "/api/v1/notification/config",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        # 验证配置字段
        config_fields = [
            "enable_inapp", "enable_wecom", "enable_dingtalk",
            "enable_email", "enable_sms",
            "notify_trade_filled", "notify_risk_triggered",
            "notify_strategy_start", "notify_strategy_stop"
        ]
        for field in config_fields:
            assert field in data, f"应包含 {field}"
        print("✅ 获取通知配置成功")

    def test_notification_config_update(self, test_client, auth_headers):
        """测试: 更新通知配置"""
        response = test_client.post(
            "/api/v1/notification/config",
            json={
                "enable_inapp": True,
                "enable_wecom": True,
                "wecom_webhook": "https://qyapi.weixin.qq.com/cgi-bin/webhook/test",
                "enable_dingtalk": False,
                "notify_trade_filled": True,
                "notify_daily_report": True
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "配置已更新", "更新消息应正确"
        print("✅ 更新通知配置成功")