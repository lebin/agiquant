#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_order.py

"""
订单接口测试

测试内容：
1. 订单创建
2. 订单列表查询
3. 订单详情查询
4. 订单撤销
5. 订单幂等性
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestOrderAPI:
    """订单接口测试类"""

    def test_order_create_limit(self, test_client, auth_headers, test_order_data):
        """
        测试: 创建限价订单
        预期: 订单创建成功
        """
        response = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": test_order_data["symbol"],
                "side": test_order_data["side"],
                "type": test_order_data["type"],
                "quantity": test_order_data["quantity"],
                "price": test_order_data["price"]
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "order_id" in data or "id" in data, "应返回订单ID"
        print(f"✅ 创建限价订单成功: {data.get('order_id') or data.get('id')}")

    def test_order_create_market(self, test_client, auth_headers, test_order_data):
        """
        测试: 创建市价订单
        预期: 订单创建成功
        """
        response = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": test_order_data["symbol"],
                "side": "buy",
                "type": "market",
                "quantity": 10
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "order_id" in data or "id" in data, "应返回订单ID"
        print(f"✅ 创建市价订单成功")

    def test_order_create_idempotent(self, test_client, auth_headers, test_order_data):
        """
        测试: 订单幂等性
        预期: 重复提交返回相同订单
        """
        # 生成幂等键
        import hashlib
        idempotent_key = hashlib.md5(b"test_idempotent_key").hexdigest()[:16]

        order_data = {
            "account_id": "test_account",
            "symbol": test_order_data["symbol"],
            "side": "buy",
            "type": "limit",
            "quantity": 5,
            "price": 3400.0,
            "idempotent_key": idempotent_key
        }

        # 第一次提交
        resp1 = test_client.post(
            "/api/v1/orders",
            json=order_data,
            headers=auth_headers
        )
        data1 = assert_response_ok(resp1)
        order_id1 = data1.get("order_id") or data1.get("id")

        # 第二次提交（相同幂等键）
        resp2 = test_client.post(
            "/api/v1/orders",
            json=order_data,
            headers=auth_headers
        )
        data2 = assert_response_ok(resp2)
        order_id2 = data2.get("order_id") or data2.get("id")

        assert order_id1 == order_id2, "相同幂等键应返回相同订单"
        print(f"✅ 订单幂等性验证成功")

    def test_order_list(self, test_client, auth_headers):
        """
        测试: 获取订单列表
        预期: 返回订单列表
        """
        response = test_client.get(
            "/api/v1/orders?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含订单列表"
        assert "total" in data, "应包含总数"
        print(f"✅ 获取订单列表成功: {data.get('total')} 个")

    def test_order_detail(self, test_client, auth_headers):
        """
        测试: 获取订单详情
        预期: 返回订单详细信息
        """
        # 先创建一个订单
        create_resp = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "type": "limit",
                "quantity": 5,
                "price": 3400.0
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        order_id = create_data.get("id")

        if not order_id:
            pytest.skip("无法创建订单")

        response = test_client.get(
            f"/api/v1/orders/{order_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("id") == order_id, "订单ID应匹配"
        assert "symbol" in data, "应包含品种"
        assert "side" in data, "应包含方向"
        assert "quantity" in data, "应包含数量"
        print(f"✅ 获取订单详情成功: {order_id}")

    def test_order_cancel(self, test_client, auth_headers):
        """
        测试: 撤销订单
        预期: 订单撤销成功
        """
        # 创建一个待成交订单
        create_resp = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "type": "limit",
                "quantity": 5,
                "price": 3000.0  # 远低于市价，保持待成交
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        order_id = create_data.get("id")

        if not order_id:
            pytest.skip("无法创建订单")

        response = test_client.post(
            f"/api/v1/orders/{order_id}/cancel",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "订单已撤销", "撤销消息应正确"
        print(f"✅ 撤销订单成功: {order_id}")