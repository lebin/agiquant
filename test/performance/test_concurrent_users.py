#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/performance/test_concurrent_users.py

"""
并发用户性能测试

测试内容：
1. 10并发用户
2. 50并发用户
3. 100并发用户
"""

import pytest
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from test.conftest import assert_response_ok


class TestConcurrentUsers:
    """并发用户性能测试"""

    def test_10_concurrent_users(self, test_client, auth_headers):
        """
        测试: 10并发用户
        预期: 所有请求成功
        """
        def make_request():
            response = test_client.get(
                "/api/v1/symbol/list?page=1&page_size=10",
                headers=auth_headers
            )
            return response

        start_time = time.time()

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [f.result() for f in futures]

        elapsed = time.time() - start_time

        success_count = sum(1 for r in results if r.status_code == 200)
        print(f"   10并发: {success_count}/10 成功, 耗时 {elapsed:.3f}秒")

        assert success_count == 10, f"10并发请求失败: {success_count}/10 成功"
        print("✅ 10并发用户测试通过")

    def test_50_concurrent_users(self, test_client, auth_headers):
        """
        测试: 50并发用户
        预期: 大部分请求成功
        """
        def make_request():
            response = test_client.get(
                "/api/v1/symbol/list?page=1&page_size=10",
                headers=auth_headers
            )
            return response

        start_time = time.time()

        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(make_request) for _ in range(50)]
            results = [f.result() for f in futures]

        elapsed = time.time() - start_time

        success_count = sum(1 for r in results if r.status_code == 200)
        print(f"   50并发: {success_count}/50 成功, 耗时 {elapsed:.3f}秒")

        # 允许少量失败（限流或超时）
        assert success_count >= 40, f"50并发请求失败: {success_count}/50 成功"
        print("✅ 50并发用户测试通过")

    def test_100_concurrent_users(self, test_client, auth_headers):
        """
        测试: 100并发用户
        预期: 大部分请求成功
        """
        def make_request():
            response = test_client.get(
                "/api/v1/symbol/list?page=1&page_size=10",
                headers=auth_headers
            )
            return response

        start_time = time.time()

        with ThreadPoolExecutor(max_workers=30) as executor:
            futures = [executor.submit(make_request) for _ in range(100)]
            results = [f.result() for f in futures]

        elapsed = time.time() - start_time

        success_count = sum(1 for r in results if r.status_code == 200)
        print(f"   100并发: {success_count}/100 成功, 耗时 {elapsed:.3f}秒")

        # 允许部分失败（限流或超时）
        assert success_count >= 70, f"100并发请求失败: {success_count}/100 成功"
        print("✅ 100并发用户测试通过")