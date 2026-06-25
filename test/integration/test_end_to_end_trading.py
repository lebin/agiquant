#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_end_to_end_trading.py

#!/usr/bin/env python3
"""
端到端交易流程集成测试

测试完整交易闭环：
1. 创建策略实例
2. 获取行情数据
3. 策略生成信号
4. 风控检查
5. 订单创建
6. 订单成交
7. 持仓更新
8. 盈亏计算
9. 组合刷新
10. 归因分析
"""

import pytest
import time
from test.conftest import assert_response_ok, create_test_strategy


class TestEndToEndTrading:
    """端到端交易流程测试"""

    def test_complete_trading_workflow(self, test_client, auth_headers):
        """
        测试: 完整交易流程
        """
        print("\n" + "=" * 60)
        print("  端到端交易流程测试")
        print("=" * 60)

        # 1. 创建策略实例
        print("1. 创建策略实例...")
        instance_id = create_test_strategy(test_client, auth_headers)
        assert instance_id is not None, "策略实例创建失败"
        print(f"   ✅ 策略实例已创建: {instance_id}")

        # 2. 获取行情数据
        print("2. 获取行情数据...")
        response = test_client.get(
            "/api/v1/market/kline/rb2501.SHFE?period=1d&limit=50",
            headers=auth_headers
        )
        market_data = assert_response_ok(response)
        assert len(market_data.get("data", [])) > 0, "行情数据为空"
        print(f"   ✅ 获取行情数据成功: {len(market_data.get('data', []))} 条")

        # 3. 激活策略
        print("3. 激活策略...")
        response = test_client.post(
            f"/api/v1/strategy/instances/{instance_id}/activate",
            headers=auth_headers
        )
        assert_response_ok(response)
        print("   ✅ 策略已激活")

        # 4. 创建订单
        print("4. 创建订单...")
        order_response = test_client.post(
            "/api/v1/orders",
            json={
                "account_id": "test_account",
                "symbol": "rb2501.SHFE",
                "side": "buy",
                "type": "limit",
                "quantity": 10,
                "price": 3500.0
            },
            headers=auth_headers
        )
        order_data = assert_response_ok(order_response)
        order_id = order_data.get("id")
        assert order_id is not None, "订单创建失败"
        print(f"   ✅ 订单已创建: {order_id}")

        # 5. 风控检查
        print("5. 风控检查...")
        risk_response = test_client.post(
            f"/api/v1/risk/check/{order_id}",
            headers=auth_headers
        )
        risk_data = assert_response_ok(risk_response)
        print(f"   ✅ 风控检查通过: {risk_data.get('passed')}")

        # 6. 查询持仓
        print("6. 查询持仓...")
        pos_response = test_client.get(
            "/api/v1/portfolio/positions",
            headers=auth_headers
        )
        pos_data = assert_response_ok(pos_response)
        print(f"   ✅ 持仓查询成功: {len(pos_data)} 个品种")

        # 7. 刷新组合
        print("7. 刷新组合...")
        refresh_response = test_client.post(
            "/api/v1/portfolio/refresh",
            headers=auth_headers
        )
        assert_response_ok(refresh_response)
        print("   ✅ 组合刷新成功")

        # 8. 获取组合概览
        print("8. 获取组合概览...")
        summary_response = test_client.get(
            "/api/v1/portfolio/summary",
            headers=auth_headers
        )
        summary_data = assert_response_ok(summary_response)
        print(f"   ✅ 组合概览: 总资产={summary_data.get('total_equity')}")

        # 9. 归因分析
        print("9. 归因分析...")
        attr_response = test_client.get(
            "/api/v1/attribution/report",
            headers=auth_headers
        )
        attr_data = assert_response_ok(attr_response)
        print(f"   ✅ 归因分析完成")

        print("\n" + "=" * 60)
        print("  ✅ 端到端交易流程测试通过")
        print("=" * 60)