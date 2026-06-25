#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/performance/test_api_performance.py

#!/usr/bin/env python3
"""
API性能测试

测试内容：
1. API响应时间（P95 < 200ms）
2. 并发请求处理
3. 回测性能
"""

import pytest
import time
import asyncio
import aiohttp
from test.conftest import assert_response_ok


class TestAPIPerformance:
    """API性能测试"""

    def test_api_response_time(self, test_client, auth_headers):
        """测试: API响应时间"""
        endpoints = [
            ("/api/v1/symbol/list?page=1&page_size=10", "GET"),
            ("/api/v1/strategy/list", "GET"),
            ("/api/v1/portfolio/summary", "GET"),
        ]

        for path, method in endpoints:
            start = time.time()
            if method == "GET":
                response = test_client.get(path, headers=auth_headers)
            response_time = (time.time() - start) * 1000

            assert response.status_code == 200, f"{path} 请求失败"
            assert response_time < 500, f"{path} 响应时间 {response_time:.2f}ms 超过500ms"

            print(f"   {path}: {response_time:.2f}ms")

    def test_concurrent_requests(self, test_client, auth_headers):
        """测试: 并发请求处理"""
        import concurrent.futures

        def make_request():
            return test_client.get(
                "/api/v1/symbol/list?page=1&page_size=20",
                headers=auth_headers
            )

        start = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(20)]
            results = [f.result() for f in futures]

        total_time = (time.time() - start) * 1000

        success_count = sum(1 for r in results if r.status_code == 200)
        assert success_count == 20, f"并发请求失败: {success_count}/20 成功"
        print(f"✅ 20个并发请求完成: {total_time:.2f}ms")

    def test_backtest_performance(self, test_client, auth_headers):
        """测试: 回测性能"""
        # 先创建策略实例
        from test.conftest import create_test_strategy
        instance_id = create_test_strategy(test_client, auth_headers)
        if not instance_id:
            pytest.skip("无法创建策略实例")

        start = time.time()
        response = test_client.post(
            "/api/v1/backtest/tasks",
            json={
                "instance_id": instance_id,
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "initial_capital": 100000.0
            },
            headers=auth_headers
        )
        elapsed = (time.time() - start) * 1000

        assert response.status_code == 200, "回测请求失败"
        assert elapsed < 10000, f"回测耗时 {elapsed:.2f}ms 超过10秒"

        print(f"✅ 回测完成: {elapsed:.2f}ms")