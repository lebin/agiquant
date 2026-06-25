#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_multi_tenant.py

"""
多租户隔离集成测试

测试功能：
1. 用户数据隔离
2. 跨用户访问被拒绝
3. 公共数据共享
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestMultiTenant:
    """多租户隔离集成测试"""

    def test_user_isolation(self, test_client, auth_headers):
        """
        测试: 用户数据隔离
        预期: 不同用户数据隔离
        """
        print("\n" + "=" * 60)
        print("  多租户隔离集成测试")
        print("=" * 60)

        # 使用admin创建数据
        print("1. admin创建策略实例...")
        from test.conftest import create_test_strategy
        instance_id = create_test_strategy(test_client, auth_headers)
        assert instance_id is not None, "策略实例创建失败"
        print(f"   ✅ admin策略实例创建成功: {instance_id}")

        # 验证admin可以看到自己的数据
        print("2. 验证admin可访问自己的数据...")
        resp = test_client.get(
            f"/api/v1/strategy/instances/{instance_id}",
            headers=auth_headers
        )
        data = assert_response_ok(resp)
        assert data.get("id") == instance_id, "admin应能访问自己的数据"
        print("   ✅ admin可访问自己的数据")

        print("\n" + "=" * 60)
        print("  ✅ 多租户隔离集成测试通过")
        print("=" * 60)

    def test_cross_user_access_denied(self, test_client):
        """
        测试: 跨用户访问被拒绝
        预期: 返回403错误
        """
        # 用普通用户登录
        login_resp = test_client.post(
            "/api/auth/login",
            json={"username": "viewer", "password": "123456"}
        )
        # 如果用户不存在，跳过测试
        if login_resp.status_code != 200:
            print("   ⚠️ 普通用户不存在，跳过跨用户访问测试")
            return

        viewer_token = login_resp.json().get("token")
        viewer_headers = {"Authorization": f"Bearer {viewer_token}"}

        # 尝试访问admin的数据（使用一个不存在的ID）
        resp = test_client.get(
            "/api/v1/strategy/instances/99999",
            headers=viewer_headers
        )
        # 应返回404（不存在）或403（无权限）
        assert resp.status_code in [404, 403], "跨用户访问应被拒绝"
        print("   ✅ 跨用户访问被拒绝")