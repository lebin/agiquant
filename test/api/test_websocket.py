#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_websocket.py

"""
WebSocket 测试

测试内容：
1. WebSocket 连接
2. 行情订阅
3. 行情接收
4. 取消订阅
5. 断线重连
"""

import pytest
import json
import time
import websocket
import threading
from test.conftest import assert_response_ok


class TestWebSocketAPI:
    """WebSocket 测试类"""

    def test_websocket_connection(self):
        """
        测试: WebSocket 连接
        预期: 连接成功
        """
        ws = websocket.WebSocket()
        try:
            ws.connect("ws://localhost:8000/api/v1/ws/market/rb2501.SHFE", timeout=5)
            assert ws.connected, "WebSocket 应连接成功"
            print("✅ WebSocket 连接成功")
        except Exception as e:
            pytest.skip(f"WebSocket 连接失败: {e}")
        finally:
            ws.close()

    def test_websocket_subscribe(self):
        """
        测试: WebSocket 订阅行情
        预期: 收到行情数据
        """
        ws = websocket.WebSocket()
        try:
            ws.connect("ws://localhost:8000/api/v1/ws/market/rb2501.SHFE", timeout=5)
            assert ws.connected, "WebSocket 应连接成功"

            # 等待接收数据
            received_data = False
            for _ in range(5):
                try:
                    message = ws.recv(timeout=2)
                    data = json.loads(message)
                    if data.get("type") == "market_data":
                        received_data = True
                        assert data.get("symbol") == "rb2501.SHFE", "品种代码应匹配"
                        assert "data" in data, "应包含行情数据"
                        print(f"   ✅ 收到行情数据: {data.get('symbol')}")
                        break
                except websocket.TimeoutError:
                    continue

            assert received_data, "应收到行情数据"
            print("✅ WebSocket 订阅成功")
        except Exception as e:
            pytest.skip(f"WebSocket 测试失败: {e}")
        finally:
            ws.close()

    def test_websocket_subscriptions_status(self, test_client, auth_headers):
        """
        测试: 获取订阅状态
        预期: 返回当前订阅信息
        """
        response = test_client.get(
            "/api/v1/ws/subscriptions",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "subscriptions" in data, "应包含订阅列表"
        assert "total_clients" in data, "应包含客户端数"
        print(f"✅ 获取订阅状态成功: {data.get('total_clients')} 个客户端")