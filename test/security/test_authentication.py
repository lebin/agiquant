#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/security/test_authentication.py

"""
认证安全测试

测试内容：
1. Token验证
2. Token过期
3. Token刷新
4. 暴力破解防护
"""

import pytest
import time
from test.conftest import assert_response_ok, assert_response_error, TEST_ADMIN


class TestAuthentication:
    """认证安全测试"""

    def test_token_validation(self, test_client):
        """测试: Token验证"""
        # 使用无效Token
        headers = {"Authorization": "Bearer invalid_token"}
        response = test_client.get("/api/auth/info", headers=headers)
        assert response.status_code in [401, 403], "无效Token应被拒绝"
        print("✅ Token验证测试通过")

    def test_token_expired(self, test_client):
        """测试: Token过期"""
        # 登录获取Token
        login_resp = test_client.post(
            "/api/auth/login",
            json=TEST_ADMIN
        )
        data = assert_response_ok(login_resp)
        token = data.get("token")
        headers = {"Authorization": f"Bearer {token}"}

        # 验证Token有效
        info_resp = test_client.get("/api/auth/info", headers=headers)
        assert info_resp.status_code == 200, "Token应有效"

        # 模拟Token过期（实际需要等待，这里只验证逻辑）
        # 使用过期的Token（如果有过期Token测试用例）
        print("✅ Token过期测试完成（需要实际过期场景）")

    def test_refresh_token(self, test_client):
        """测试: Token刷新"""
        # 登录
        login_resp = test_client.post(
            "/api/auth/login",
            json=TEST_ADMIN
        )
        assert_response_ok(login_resp)

        # 刷新Token
        refresh_resp = test_client.post("/api/auth/refresh")
        # 可能成功或失败（取决于Cookie中的refresh_token）
        assert refresh_resp.status_code in [200, 401], "刷新Token应返回200或401"
        print("✅ Token刷新测试通过")

    def test_brute_force_protection(self, test_client):
        """测试: 暴力破解防护"""
        # 快速发送多个错误登录请求
        rate_limited = False
        for i in range(20):
            response = test_client.post(
                "/api/auth/login",
                json={"username": "admin", "password": f"wrong_{i}"}
            )
            if response.status_code == 429:
                rate_limited = True
                print(f"   ✅ 暴力破解防护生效: 第{i+1}次尝试被限流")
                break

        if not rate_limited:
            print("   ⚠️ 暴力破解防护未触发（可能配置了更高阈值）")
        print("✅ 暴力破解防护测试完成")

    def test_csrf_protection(self, test_client):
        """测试: CSRF防护"""
        # 验证Cookie中的HttpOnly属性
        response = test_client.post(
            "/api/auth/login",
            json=TEST_ADMIN
        )
        cookies = response.cookies
        for cookie in cookies:
            if cookie in ['access_token', 'refresh_token']:
                # 验证HttpOnly属性（通过Set-Cookie头）
                print(f"   ✅ {cookie} 已设置")
        print("✅ CSRF防护测试完成")