#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_backtest.py

"""
回测接口测试

测试内容：
1. 回测任务创建
2. 回测任务列表查询
3. 回测任务详情查询
4. 回测任务删除
5. 回测报告生成
6. 组合回测
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error, create_test_strategy


class TestBacktestAPI:
    """回测接口测试类"""

    def test_backtest_task_create(self, test_client, auth_headers):
        """
        测试: 创建回测任务
        预期: 回测任务创建成功
        """
        # 先创建策略实例
        instance_id = create_test_strategy(test_client, auth_headers)
        if not instance_id:
            pytest.skip("无法创建策略实例")

        response = test_client.post(
            "/api/v1/backtest/tasks",
            json={
                "instance_id": instance_id,
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "initial_capital": 100000.0,
                "commission_rate": 0.0003,
                "slippage": 0.001
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "task_id" in data, "应返回任务ID"
        assert "result" in data or "message" in data, "应返回结果或消息"
        print(f"✅ 创建回测任务成功: {data.get('task_id')}")

    def test_backtest_task_list(self, test_client, auth_headers):
        """
        测试: 获取回测任务列表
        预期: 返回任务列表
        """
        response = test_client.get(
            "/api/v1/backtest/tasks?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含任务列表"
        assert "total" in data, "应包含总数"
        print(f"✅ 获取回测任务列表成功: {data.get('total')} 个")

    def test_backtest_task_detail(self, test_client, auth_headers):
        """
        测试: 获取回测任务详情
        预期: 返回任务详情
        """
        # 先获取任务列表
        list_resp = test_client.get(
            "/api/v1/backtest/tasks?page=1&page_size=1",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        tasks = list_data.get("items", [])
        if not tasks:
            pytest.skip("没有可用的回测任务")

        task_id = tasks[0].get("id")

        response = test_client.get(
            f"/api/v1/backtest/tasks/{task_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("id") == task_id, "任务ID应匹配"
        assert "status" in data, "应包含状态"
        print(f"✅ 获取回测任务详情成功: {task_id}")

    def test_backtest_task_delete(self, test_client, auth_headers):
        """
        测试: 删除回测任务
        预期: 任务删除成功
        """
        # 先创建任务
        instance_id = create_test_strategy(test_client, auth_headers)
        if not instance_id:
            pytest.skip("无法创建策略实例")

        create_resp = test_client.post(
            "/api/v1/backtest/tasks",
            json={
                "instance_id": instance_id,
                "start_date": "2025-01-01",
                "end_date": "2025-01-31",
                "initial_capital": 100000.0
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        task_id = create_data.get("task_id")

        response = test_client.delete(
            f"/api/v1/backtest/tasks/{task_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "回测任务已删除", "删除消息应正确"
        print(f"✅ 删除回测任务成功: {task_id}")

    def test_backtest_report_generate(self, test_client, auth_headers):
        """
        测试: 生成回测报告
        预期: 报告生成成功
        """
        # 先获取已完成的任务
        list_resp = test_client.get(
            "/api/v1/backtest/tasks?page=1&page_size=10&status=completed",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        tasks = list_data.get("items", [])
        if not tasks:
            pytest.skip("没有已完成的任务")

        task_id = tasks[0].get("id")

        response = test_client.post(
            f"/api/v1/backtest/tasks/{task_id}/report?format=html",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("format") == "html", "格式应为 html"
        assert "download_url" in data, "应包含下载地址"
        print(f"✅ 生成回测报告成功: {data.get('download_url')}")

    def test_portfolio_backtest(self, test_client, auth_headers):
        """
        测试: 组合回测
        预期: 组合回测执行成功
        """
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
        data = assert_response_ok(response)

        assert "message" in data, "应包含消息"
        assert "result" in data, "应包含结果"
        print(f"✅ 组合回测成功")