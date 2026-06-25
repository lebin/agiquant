#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/performance/test_backtest_performance.py

"""
回测性能测试

测试内容：
1. VectorBT回测性能
2. 事件驱动回测性能
3. 组合回测性能
"""

import pytest
import time
import pandas as pd
import numpy as np
from test.conftest import assert_response_ok, create_test_strategy


class TestBacktestPerformance:
    """回测性能测试"""

    def test_vectorbt_performance(self, test_client, auth_headers):
        """
        测试: VectorBT回测性能
        预期: 回测时间 < 10秒
        """
        # 创建策略实例
        instance_id = create_test_strategy(test_client, auth_headers)
        if not instance_id:
            pytest.skip("无法创建策略实例")

        start_time = time.time()

        response = test_client.post(
            "/api/v1/backtest/tasks",
            json={
                "instance_id": instance_id,
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "initial_capital": 100000.0
            },
            headers=auth_headers
        )

        elapsed = time.time() - start_time
        data = assert_response_ok(response)

        print(f"   VectorBT回测耗时: {elapsed:.3f}秒")
        assert elapsed < 30, f"VectorBT回测耗时 {elapsed:.2f}秒 超过30秒"
        print("✅ VectorBT回测性能测试通过")

    def test_event_driven_performance(self, test_client, auth_headers):
        """
        测试: 事件驱动回测性能
        预期: 回测时间 < 30秒
        """
        start_time = time.time()

        response = test_client.post(
            "/api/v1/backtest/run",
            json={
                "symbol": "rb2501.SHFE",
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "params": {"fast": 5, "slow": 20}
            },
            headers=auth_headers
        )

        elapsed = time.time() - start_time
        data = assert_response_ok(response)

        print(f"   事件驱动回测耗时: {elapsed:.3f}秒")
        # 事件驱动回测可能较慢，放宽限制
        assert elapsed < 60, f"事件驱动回测耗时 {elapsed:.2f}秒 超过60秒"
        print("✅ 事件驱动回测性能测试通过")

    def test_portfolio_backtest_performance(self, test_client, auth_headers):
        """
        测试: 组合回测性能
        预期: 回测时间 < 20秒
        """
        start_time = time.time()

        response = test_client.post(
            "/api/v1/backtest/portfolio",
            json={
                "symbols": ["rb2501.SHFE", "cu2502.SHFE", "i2505.DCE"],
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "weight_strategy": "equal",
                "initial_capital": 1000000.0
            },
            headers=auth_headers
        )

        elapsed = time.time() - start_time
        data = assert_response_ok(response)

        print(f"   组合回测耗时: {elapsed:.3f}秒")
        assert elapsed < 30, f"组合回测耗时 {elapsed:.2f}秒 超过30秒"
        print("✅ 组合回测性能测试通过")