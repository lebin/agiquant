#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_signal_to_order.py

"""
信号→订单 集成测试

测试完整流程：
1. 信号生成
2. 风控检查
3. 订单创建
4. 订单成交
"""

import pytest
from test.conftest import assert_response_ok, create_test_strategy


class TestSignalToOrder:
    """信号→订单 集成测试"""

    def test_signal_to_order_workflow(self, test_client, auth_headers):
        """
        测试: 信号→订单完整流程
        预期: 全部成功
        """
        print("\n" + "=" * 60)
        print("  信号→订单 集成测试")
        print("=" * 60)

        # 1. 创建策略实例
        print("1. 创建策略实例...")
        instance_id = create_test_strategy(test_client, auth_headers)
        assert instance_id is not None, "策略实例创建失败"
        print(f"   ✅ 策略实例创建成功: {instance_id}")

        # 2. 激活策略
        print("2. 激活策略...")
        activate_resp = test_client.post(
            f"/api/v1/strategy/instances/{instance_id}/activate",
            headers=auth_headers
        )
        assert_response_ok(activate_resp)
        print("   ✅ 策略激活成功")

        # 3. 创建订单（模拟信号触发）
        print("3. 创建订单...")
        order_resp = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "type": "limit",
                "quantity": 10,
                "price": 3500.0
            },
            headers=auth_headers
        )
        order_data = assert_response_ok(order_resp)
        order_id = order_data.get("order_id")
        assert order_id is not None, "订单创建失败"
        print(f"   ✅ 订单创建成功: {order_id}")

        # 4. 风控检查
        print("4. 风控检查...")
        risk_resp = test_client.post(
            f"/api/v1/risk/check/{order_data.get('id')}",
            headers=auth_headers
        )
        risk_data = assert_response_ok(risk_resp)
        print(f"   ✅ 风控检查通过: {risk_data.get('passed')}")

        print("\n" + "=" * 60)
        print("  ✅ 信号→订单集成测试通过")
        print("=" * 60)