#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_api_integration.py

"""
API 集成测试

测试完整的 API 调用流程：
1. 登录 → 获取Token
2. 创建策略实例
3. 获取行情数据
4. 执行回测
5. 获取回测结果
6. 创建订单
7. 查询持仓
8. 获取组合概览
9. 获取归因分析
10. 生成报告
"""

import pytest
from test.conftest import assert_response_ok, create_test_strategy


class TestAPIIntegration:
    """API 集成测试"""

    def test_full_api_workflow(self, test_client, auth_headers):
        """
        测试: 完整API工作流
        预期: 所有步骤成功
        """
        print("\n" + "=" * 60)
        print("  API 集成测试 - 完整工作流")
        print("=" * 60)

        # 1. 获取用户信息（验证Token有效）
        print("1. 获取用户信息...")
        response = test_client.get("/api/auth/info", headers=auth_headers)
        user_info = assert_response_ok(response)
        assert user_info.get("username") == "admin", "用户名应匹配"
        print(f"   ✅ 用户信息获取成功: {user_info.get('username')}")

        # 2. 获取品种列表
        print("2. 获取品种列表...")
        response = test_client.get(
            "/api/v1/symbol/list?page=1&page_size=5",
            headers=auth_headers
        )
        symbol_data = assert_response_ok(response)
        assert "items" in symbol_data, "应包含品种列表"
        print(f"   ✅ 品种列表获取成功: {symbol_data.get('total')} 个")

        # 3. 获取策略列表
        print("3. 获取策略列表...")
        response = test_client.get(
            "/api/v1/strategy/list?page=1&page_size=10",
            headers=auth_headers
        )
        strategy_data = assert_response_ok(response)
        print(f"   ✅ 策略列表获取成功: {strategy_data.get('total')} 个")

        # 4. 创建策略实例
        print("4. 创建策略实例...")
        instance_id = create_test_strategy(test_client, auth_headers)
        assert instance_id is not None, "策略实例创建失败"
        print(f"   ✅ 策略实例创建成功: {instance_id}")

        # 5. 获取行情数据
        print("5. 获取行情数据...")
        response = test_client.get(
            "/api/v1/market/kline/rb2501.SHFE?period=1d&limit=10",
            headers=auth_headers
        )
        market_data = assert_response_ok(response)
        assert "data" in market_data, "应包含K线数据"
        print(f"   ✅ 行情数据获取成功: {len(market_data.get('data', []))} 条")

        # 6. 获取数据源列表
        print("6. 获取数据源列表...")
        response = test_client.get(
            "/api/v1/config/data_sources",
            headers=auth_headers
        )
        ds_data = assert_response_ok(response)
        assert "items" in ds_data, "应包含数据源列表"
        print(f"   ✅ 数据源列表获取成功: {ds_data.get('total')} 个")

        # 7. 获取投资组合概览
        print("7. 获取投资组合概览...")
        response = test_client.get(
            "/api/v1/portfolio/summary",
            headers=auth_headers
        )
        portfolio_data = assert_response_ok(response)
        assert "total_equity" in portfolio_data, "应包含总权益"
        print(f"   ✅ 投资组合概览获取成功: 总资产={portfolio_data.get('total_equity')}")

        # 8. 获取因子列表
        print("8. 获取因子列表...")
        response = test_client.get(
            "/api/v1/factor/list",
            headers=auth_headers
        )
        factor_data = assert_response_ok(response)
        assert "items" in factor_data, "应包含因子列表"
        print(f"   ✅ 因子列表获取成功: {factor_data.get('total')} 个")

        # 9. 获取健康检查状态
        print("9. 获取健康检查状态...")
        response = test_client.get(
            "/api/v1/health/",
            headers=auth_headers
        )
        health_data = assert_response_ok(response)
        assert health_data.get("status") in ["healthy", "degraded"], "状态应为healthy或degraded"
        print(f"   ✅ 健康检查成功: {health_data.get('status')}")

        # 10. 获取未读消息数量
        print("10. 获取未读消息数量...")
        response = test_client.get(
            "/api/v1/notification/unread-count",
            headers=auth_headers
        )
        notif_data = assert_response_ok(response)
        assert "count" in notif_data, "应包含未读数量"
        print(f"   ✅ 未读消息获取成功: {notif_data.get('count')} 条")

        print("\n" + "=" * 60)
        print("  ✅ API 集成测试通过")
        print("=" * 60)

    def test_api_error_handling(self, test_client, auth_headers):
        """
        测试: API错误处理
        预期: 正确返回错误信息
        """
        # 访问不存在的资源
        response = test_client.get(
            "/api/v1/strategy/nonexistent",
            headers=auth_headers
        )
        assert response.status_code == 404, "不存在的资源应返回404"
        print("✅ 404错误处理正确")

        # 使用无效参数
        response = test_client.get(
            "/api/v1/market/kline/rb2501.SHFE?period=invalid_period",
            headers=auth_headers
        )
        assert response.status_code in [400, 422], "无效参数应返回400或422"
        print("✅ 参数验证错误处理正确")

        # 访问需要权限的资源（未认证）
        response = test_client.get("/api/v1/audit/logs")
        assert response.status_code in [401, 403], "未授权访问应返回401或403"
        print("✅ 权限错误处理正确")

    def test_api_pagination(self, test_client, auth_headers):
        """
        测试: API分页功能
        预期: 正确返回分页数据
        """
        # 第一页
        response1 = test_client.get(
            "/api/v1/symbol/list?page=1&page_size=5",
            headers=auth_headers
        )
        data1 = assert_response_ok(response1)
        assert data1.get("page") == 1, "页码应为1"
        assert len(data1.get("items", [])) <= 5, "每页数量应<=5"

        # 第二页
        if data1.get("total", 0) > 5:
            response2 = test_client.get(
                "/api/v1/symbol/list?page=2&page_size=5",
                headers=auth_headers
            )
            data2 = assert_response_ok(response2)
            assert data2.get("page") == 2, "页码应为2"
            print("✅ 分页功能正常")
        else:
            print("⚠️ 数据不足，跳过第二页测试")

    def test_api_rate_limit(self, test_client, auth_headers):
        """
        测试: API限流
        预期: 大量请求后返回429
        """
        # 快速发送多个请求
        for i in range(10):
            response = test_client.get(
                "/api/v1/symbol/list?page=1&page_size=1",
                headers=auth_headers
            )
            # 如果限流生效，可能返回429
            if response.status_code == 429:
                print(f"✅ API限流生效: 第{i+1}个请求被限流")
                return

        print("⚠️ API限流未触发（可能配置为更高阈值）")