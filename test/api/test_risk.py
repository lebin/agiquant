#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_risk.py

"""
风控接口测试

测试内容：
1. 风控规则 CRUD
2. 规则启用/禁用（乐观锁）
3. 订单风控检查
4. 风险监控面板
5. 熔断规则管理
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestRiskAPI:
    """风控接口测试类"""

    def test_risk_rule_create(self, test_client, auth_headers):
        """
        测试: 创建风控规则
        预期: 规则创建成功
        """
        response = test_client.post(
            "/api/v1/risk/rules",
            json={
                "name": "测试单笔最大金额限制",
                "rule_type": "max_order_value",
                "parameters": {"max_value": 1000000},
                "priority": 10,
                "description": "单笔订单金额不超过100万"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "id" in data, "应返回规则ID"
        print(f"✅ 创建风控规则成功: {data.get('id')}")

    def test_risk_rule_list(self, test_client, auth_headers):
        """
        测试: 获取风控规则列表
        预期: 返回规则列表
        """
        response = test_client.get(
            "/api/v1/risk/rules?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含规则列表"
        assert "total" in data, "应包含总数"
        print(f"✅ 获取风控规则列表成功: {data.get('total')} 个")

    def test_risk_rule_update(self, test_client, auth_headers):
        """
        测试: 更新风控规则（乐观锁）
        预期: 规则更新成功
        """
        # 先创建规则
        create_resp = test_client.post(
            "/api/v1/risk/rules",
            json={
                "name": "待更新规则",
                "rule_type": "position_limit",
                "parameters": {"max_position_ratio": 0.8},
                "priority": 5
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        rule_id = create_data.get("id")

        if not rule_id:
            pytest.skip("无法创建风控规则")

        # 获取版本号
        list_resp = test_client.get(
            f"/api/v1/risk/rules?page=1&page_size=20",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        rule = next((r for r in list_data.get("items", []) if r.get("id") == rule_id), None)
        version = rule.get("version", 1) if rule else 1

        # 更新规则
        response = test_client.put(
            f"/api/v1/risk/rules/{rule_id}",
            json={
                "name": "更新后的规则名称",
                "priority": 20,
                "version": version,
                "parameters": {"max_position_ratio": 0.9}
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "风控规则更新成功", "更新消息应正确"
        print(f"✅ 更新风控规则成功: {rule_id}")

    def test_risk_rule_enable_disable(self, test_client, auth_headers):
        """
        测试: 启用/禁用风控规则（乐观锁）
        预期: 状态切换成功
        """
        # 先创建规则
        create_resp = test_client.post(
            "/api/v1/risk/rules",
            json={
                "name": "测试启用禁用规则",
                "rule_type": "daily_max_loss",
                "parameters": {"max_loss": 5000},
                "priority": 1
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        rule_id = create_data.get("id")

        if not rule_id:
            pytest.skip("无法创建风控规则")

        # 禁用
        disable_resp = test_client.post(
            f"/api/v1/risk/rules/{rule_id}/disable",
            headers=auth_headers
        )
        assert_response_ok(disable_resp)
        print(f"   ✅ 禁用规则成功")

        # 启用
        enable_resp = test_client.post(
            f"/api/v1/risk/rules/{rule_id}/enable",
            headers=auth_headers
        )
        assert_response_ok(enable_resp)
        print(f"   ✅ 启用规则成功")

    def test_risk_order_check(self, test_client, auth_headers):
        """
        测试: 订单风控检查
        预期: 返回风控检查结果
        """
        # 先创建订单
        order_resp = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "type": "limit",
                "quantity": 1000,
                "price": 10000.0
            },
            headers=auth_headers
        )
        order_data = assert_response_ok(order_resp)
        order_id = order_data.get("id")

        if not order_id:
            pytest.skip("无法创建订单")

        response = test_client.post(
            f"/api/v1/risk/check/{order_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "passed" in data, "应包含检查结果"
        print(f"✅ 订单风控检查完成: {'通过' if data.get('passed') else '未通过'}")

    def test_risk_monitor(self, test_client, auth_headers):
        """
        测试: 风险监控面板
        预期: 返回监控数据
        """
        response = test_client.get(
            "/api/v1/risk/monitor",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "total_positions" in data, "应包含总持仓"
        assert "daily_pnl" in data, "应包含今日盈亏"
        print(f"✅ 获取风险监控数据成功")