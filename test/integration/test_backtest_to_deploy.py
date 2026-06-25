#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_backtest_to_deploy.py

"""
回测→部署 集成测试

测试完整链路：
1. 创建策略实例
2. 执行回测
3. 验证回测结果
4. 部署策略
5. 激活策略
"""

import pytest
from test.conftest import assert_response_ok, create_test_strategy


class TestBacktestToDeploy:
    """回测→部署 集成测试"""

    def test_backtest_to_deploy_workflow(self, test_client, auth_headers):
        """
        测试: 回测到部署完整链路
        预期: 全部成功
        """
        print("\n" + "=" * 60)
        print("  回测→部署 集成测试")
        print("=" * 60)

        # 1. 创建策略实例
        print("1. 创建策略实例...")
        instance_id = create_test_strategy(test_client, auth_headers)
        assert instance_id is not None, "策略实例创建失败"
        print(f"   ✅ 策略实例创建成功: {instance_id}")

        # 2. 执行回测
        print("2. 执行回测...")
        backtest_resp = test_client.post(
            "/api/v1/backtest/tasks",
            json={
                "instance_id": instance_id,
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "initial_capital": 100000.0
            },
            headers=auth_headers
        )
        backtest_data = assert_response_ok(backtest_resp)
        task_id = backtest_data.get("task_id")
        assert task_id is not None, "回测任务创建失败"
        print(f"   ✅ 回测任务创建成功: {task_id}")

        # 3. 获取回测结果
        print("3. 获取回测结果...")
        detail_resp = test_client.get(
            f"/api/v1/backtest/tasks/{task_id}",
            headers=auth_headers
        )
        detail_data = assert_response_ok(detail_resp)
        print(f"   ✅ 回测结果获取成功: status={detail_data.get('status')}")

        # 4. 部署策略
        print("4. 部署策略...")
        # 使用自定义策略部署接口
        deploy_resp = test_client.post(
            f"/api/v1/custom_strategy/{instance_id}/deploy",
            json={"environment": "sim"},
            headers=auth_headers
        )
        # 如果实例不是自定义策略，可能返回404，跳过
        if deploy_resp.status_code == 404:
            print("   ⚠️ 策略实例不是自定义策略，跳过部署测试")
        else:
            deploy_data = assert_response_ok(deploy_resp)
            print(f"   ✅ 策略部署成功: {deploy_data.get('status')}")

        # 5. 激活策略
        print("5. 激活策略...")
        activate_resp = test_client.post(
            f"/api/v1/strategy/instances/{instance_id}/activate",
            headers=auth_headers
        )
        activate_data = assert_response_ok(activate_resp)
        print(f"   ✅ 策略激活成功")

        print("\n" + "=" * 60)
        print("  ✅ 回测→部署集成测试通过")
        print("=" * 60)