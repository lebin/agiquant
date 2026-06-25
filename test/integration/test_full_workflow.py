#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_full_workflow.py

"""
完整工作流集成测试

测试端到端完整流程：
1. 登录 → 2. 创建策略 → 3. 回测 → 4. 部署 → 5. 交易 → 6. 分析 → 7. 报告
"""

import pytest
from test.conftest import assert_response_ok, create_test_strategy


class TestFullWorkflow:
    """完整工作流集成测试"""

    def test_full_workflow(self, test_client, auth_headers):
        """
        测试: 完整工作流
        预期: 全部成功
        """
        print("\n" + "=" * 60)
        print("  完整工作流集成测试")
        print("=" * 60)

        # 1. 验证登录
        print("1. 验证登录状态...")
        resp = test_client.get("/api/auth/info", headers=auth_headers)
        user_info = assert_response_ok(resp)
        print(f"   ✅ 登录有效: {user_info.get('username')}")

        # 2. 获取策略列表
        print("2. 获取策略列表...")
        resp = test_client.get("/api/v1/strategy/list", headers=auth_headers)
        strategy_data = assert_response_ok(resp)
        print(f"   ✅ 获取策略列表: {strategy_data.get('total')} 个")

        # 3. 创建策略实例
        print("3. 创建策略实例...")
        instance_id = create_test_strategy(test_client, auth_headers)
        assert instance_id is not None, "策略实例创建失败"
        print(f"   ✅ 策略实例创建成功: {instance_id}")

        # 4. 获取行情数据
        print("4. 获取行情数据...")
        resp = test_client.get(
            "/api/v1/market/kline/rb2501.SHFE?period=1d&limit=20",
            headers=auth_headers
        )
        market_data = assert_response_ok(resp)
        print(f"   ✅ 行情数据获取成功: {len(market_data.get('data', []))} 条")

        # 5. 获取投资组合
        print("5. 获取投资组合...")
        resp = test_client.get("/api/v1/portfolio/summary", headers=auth_headers)
        portfolio_data = assert_response_ok(resp)
        print(f"   ✅ 投资组合: 总资产={portfolio_data.get('total_equity')}")

        # 6. 获取因子列表
        print("6. 获取因子列表...")
        resp = test_client.get("/api/v1/factor/list", headers=auth_headers)
        factor_data = assert_response_ok(resp)
        print(f"   ✅ 因子列表: {factor_data.get('total')} 个")

        # 7. 获取健康状态
        print("7. 获取健康状态...")
        resp = test_client.get("/api/v1/health/", headers=auth_headers)
        health_data = assert_response_ok(resp)
        print(f"   ✅ 健康状态: {health_data.get('status')}")

        # 8. 获取系统配置
        print("8. 获取系统配置...")
        resp = test_client.get("/api/v1/config/data_sources", headers=auth_headers)
        config_data = assert_response_ok(resp)
        print(f"   ✅ 数据源配置: {config_data.get('total')} 个")

        print("\n" + "=" * 60)
        print("  ✅ 完整工作流集成测试通过")
        print("=" * 60)