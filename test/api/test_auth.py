#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_auth.py

"""
认证接口测试

测试内容：
1. 用户登录 (正反案例)
2. 获取用户信息
3. 刷新 Token
4. 用户登出
5. 修改密码
6. 验证码获取
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error, TEST_ADMIN


class TestAuthAPI:
    """认证接口测试类"""

    def test_login_success(self, test_client):
        """
        测试: 登录成功
        预期: 返回 token 和用户信息
        """
        response = test_client.post(
            "/api/auth/login",
            json={
                "username": TEST_ADMIN["username"],
                "password": TEST_ADMIN["password"]
            }
        )
        data = assert_response_ok(response)

        assert "token" in data, "响应应包含 token"
        assert "user_info" in data, "响应应包含用户信息"
        assert data["user_info"]["username"] == TEST_ADMIN["username"], "用户名应匹配"

        print(f"✅ 登录成功: {TEST_ADMIN['username']}")

    def test_login_failed_wrong_password(self, test_client):
        """
        测试: 登录失败 - 密码错误
        预期: 返回 401 错误
        """
        response = test_client.post(
            "/api/auth/login",
            json={
                "username": TEST_ADMIN["username"],
                "password": "wrongpassword"
            }
        )
        assert_response_error(response, 401)
        print("✅ 密码错误登录被拒绝")

    def test_login_failed_user_not_found(self, test_client):
        """
        测试: 登录失败 - 用户不存在
        预期: 返回 401 错误
        """
        response = test_client.post(
            "/api/auth/login",
            json={
                "username": "nonexistent_user",
                "password": "password123"
            }
        )
        assert_response_error(response, 401)
        print("✅ 不存在的用户登录被拒绝")

    def test_get_user_info_success(self, test_client, auth_headers):
        """
        测试: 获取用户信息成功
        预期: 返回用户详细信息
        """
        response = test_client.get("/api/auth/info", headers=auth_headers)
        data = assert_response_ok(response)

        assert "username" in data, "应包含用户名"
        assert "roles" in data, "应包含角色"
        assert "permissions" in data, "应包含权限"
        print(f"✅ 获取用户信息成功: {data.get('username')}")

    def test_get_user_info_unauthorized(self, test_client):
        """
        测试: 未授权获取用户信息
        预期: 返回 401 错误
        """
        response = test_client.get("/api/auth/info")
        assert_response_error(response, 401)
        print("✅ 未授权访问被拒绝")

    def test_refresh_token_success(self, test_client):
        """
        测试: Token 刷新成功
        预期: 返回新的 Token
        """
        # 先登录获取 refresh_token
        login_resp = test_client.post(
            "/api/auth/login",
            json={
                "username": TEST_ADMIN["username"],
                "password": TEST_ADMIN["password"]
            }
        )
        # 从 Cookie 获取 refresh_token
        cookies = login_resp.cookies
        refresh_token = cookies.get("refresh_token")

        assert refresh_token, "应包含 refresh_token"

        response = test_client.post("/api/auth/refresh", cookies={"refresh_token": refresh_token})
        data = assert_response_ok(response)

        assert "message" in data, "应包含消息"
        print("✅ Token 刷新成功")

    def test_logout_success(self, test_client, auth_headers):
        """
        测试: 登出成功
        预期: Token 失效
        """
        response = test_client.post("/api/auth/logout", headers=auth_headers)
        data = assert_response_ok(response)

        assert data.get("message") == "登出成功", "登出消息应正确"

        # 验证 Token 已失效
        info_resp = test_client.get("/api/auth/info", headers=auth_headers)
        assert info_resp.status_code == 401, "Token 应已失效"
        print("✅ 登出成功")

    def test_change_password_success(self, test_client, auth_headers):
        """
        测试: 修改密码成功
        预期: 密码更新成功
        """
        response = test_client.put(
            "/api/auth/password",
            json={
                "old_password": TEST_ADMIN["password"],
                "new_password": "newpass123"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "密码修改成功", "密码应修改成功"
        print("✅ 修改密码成功")

    def test_change_password_wrong_old(self, test_client, auth_headers):
        """
        测试: 修改密码 - 旧密码错误
        预期: 返回 400 错误
        """
        response = test_client.put(
            "/api/auth/password",
            json={
                "old_password": "wrong_old_password",
                "new_password": "newpass123"
            },
            headers=auth_headers
        )
        assert_response_error(response, 400)
        print("✅ 旧密码错误被拒绝")

    def test_get_verification_code(self, test_client):
        """
        测试: 获取验证码
        预期: 返回验证码 UUID
        """
        response = test_client.get("/api/auth/code")
        data = assert_response_ok(response)

        assert "uuid" in data, "应包含 UUID"
        assert "captcha_enabled" in data, "应包含验证码启用状态"
        print(f"✅ 获取验证码成功: {data.get('uuid')}")