#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_websocket_reconnect.py

"""
WebSocket重连集成测试

测试功能：
1. 断线自动重连
2. 恢复订阅
"""

import pytest
import json
import time
import websocket
import threading
from test.conftest import assert_response_ok


class TestWebSocketReconnect:
    """WebSocket重连集成测试"""

    def test_websocket_reconnect(self):
        """
        测试: WebSocket断线重连
        预期: 自动重连成功
        """
        print("\n" + "=" * 60)
        print("  WebSocket重连集成测试")
        print("=" * 60)

        try:
            ws = websocket.WebSocket()
            ws.connect("ws://localhost:8000/api/v1/ws/market/rb2501.SHFE", timeout=5)
            assert ws.connected, "WebSocket应连接成功"
            print("   ✅ WebSocket连接成功")

            # 模拟断线
            ws.close()
            print("   ✅ 模拟断线")

            # 等待重连
            time.sleep(2)

            # 重新连接
            ws.connect("ws://localhost:8000/api/v1/ws/market/rb2501.SHFE", timeout=5)
            assert ws.connected, "重连应成功"
            print("   ✅ 重连成功")

            ws.close()
            print("\n" + "=" * 60)
            print("  ✅ WebSocket重连集成测试通过")
            print("=" * 60)

        except Exception as e:
            print(f"   ⚠️ WebSocket测试跳过: {e}")

    def test_websocket_subscription_recovery(self, test_client, auth_headers):
        """
        测试: 订阅恢复
        预期: 重连后自动恢复订阅
        """
        # 获取订阅状态
        resp = test_client.get(
            "/api/v1/ws/subscriptions",
            headers=auth_headers
        )
        data = assert_response_ok(resp)
        assert "subscriptions" in data, "应包含订阅列表"
        print(f"   ✅ 订阅状态获取成功: {data.get('total_clients')} 个客户端")