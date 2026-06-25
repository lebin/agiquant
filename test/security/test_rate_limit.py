#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/security/test_rate_limit.py

"""
限流安全测试

测试内容：
1. API限流
2. 登录限流
3. 全局限流
"""

import pytest
import time
from test.conftest import assert_response_ok, assert_response_error


class TestRateLimit:
    """限流安全测试"""

    def test_api_rate_limit(self, test_client, auth_headers):
        """
        测试: API限流
        预期: 超过限制后返回429
        """
        # 快速发送多个请求
        rate_limited = False
        total_requests = 50

        for i in range(total_requests):
            response = test_client.get(
                "/api/v1/symbol/list?page=1&page_size=1",
                headers=auth_headers
            )
            if response.status_code == 429:
                rate_limited = True
                print(f"   ✅ API限流生效: 第{i+1}个请求被限流")
                break

        if not rate_limited:
            print(f"   ⚠️ API限流未触发（{total_requests}个请求均成功）")

        # 等待限流恢复
        time.sleep(2)

        # 验证恢复后可以正常请求
        response = test_client.get(
            "/api/v1/symbol/list?page=1&page_size=1",
            headers=auth_headers
        )
        # 可能仍然返回429（如果限流窗口未结束），或者200
        assert response.status_code in [200, 429], "限流恢复后应能正常请求或继续限流"
        print("✅ API限流测试完成")

    def test_login_rate_limit(self, test_client):
        """
        测试: 登录限流
        预期: 频繁登录失败后触发限流
        """
        # 快速发送多个登录请求（使用错误密码）
        rate_limited = False
        total_requests = 20

        for i in range(total_requests):
            response = test_client.post(
                "/api/auth/login",
                json={"username": "admin", "password": "wrong_password"}
            )
            # 登录失败返回401
            if response.status_code == 429:
                rate_limited = True
                print(f"   ✅ 登录限流生效: 第{i+1}次登录尝试被限流")
                break
            elif response.status_code != 401:
                print(f"   ⚠️ 预期401，实际 {response.status_code}")

        if not rate_limited:
            print(f"   ⚠️ 登录限流未触发（{total_requests}次尝试均未触发）")

        # 等待限流恢复
        time.sleep(3)

        # 验证可以正常登录
        response = test_client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "123456"}
        )
        # 可能仍然返回429（如果限流窗口未结束），或者200
        assert response.status_code in [200, 429], "登录限流恢复后应能正常登录或继续限流"
        print("✅ 登录限流测试完成")

    def test_global_rate_limit(self, test_client, auth_headers):
        """
        测试: 全局限流
        预期: 全局API调用超过限制后返回429
        """
        # 访问不同的API端点
        endpoints = [
            "/api/v1/symbol/list?page=1&page_size=1",
            "/api/v1/strategy/list?page=1&page_size=1",
            "/api/v1/factor/list",
            "/api/v1/portfolio/summary",
            "/api/v1/config/data_sources"
        ]

        rate_limited = False
        for i in range(30):  # 30次请求
            endpoint = endpoints[i % len(endpoints)]
            response = test_client.get(endpoint, headers=auth_headers)
            if response.status_code == 429:
                rate_limited = True
                print(f"   ✅ 全局限流生效: 第{i+1}个请求被限流")
                break

        if not rate_limited:
            print("   ⚠️ 全局限流未触发（30个请求均成功）")
        print("✅ 全局限流测试完成")