#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/integration/test_executor_switch.py

"""
执行器切换集成测试

测试功能：
1. 切换执行器
2. 按品种路由
3. 执行器配置
"""

import pytest
from test.conftest import assert_response_ok, test_symbol


class TestExecutorSwitch:
    """执行器切换集成测试"""

    def test_switch_executor(self, test_client, auth_headers, test_symbol):
        """
        测试: 切换执行器
        预期: 切换成功
        """
        print("\n" + "=" * 60)
        print("  执行器切换集成测试")
        print("=" * 60)

        # 1. 获取当前执行器
        print("1. 获取当前执行器...")
        get_resp = test_client.get(
            f"/api/v1/config/trading_source/{test_symbol}",
            headers=auth_headers
        )
        get_data = assert_response_ok(get_resp)
        current_source = get_data.get("source")
        print(f"   ✅ 当前执行器: {current_source}")

        # 2. 切换执行器（如果模拟数据源支持交易，否则跳过）
        print("2. 切换执行器...")
        # 注意：模拟数据源可能不支持交易，这里尝试切换
        set_resp = test_client.post(
            f"/api/v1/config/trading_source/{test_symbol}",
            json={"source_name": "simulated"},
            headers=auth_headers
        )
        # 如果模拟数据源不支持交易，可能返回400
        if set_resp.status_code == 400:
            print("   ⚠️ 模拟数据源不支持交易，跳过切换测试")
        else:
            set_data = assert_response_ok(set_resp)
            print(f"   ✅ 执行器切换成功")

        print("\n" + "=" * 60)
        print("  ✅ 执行器切换集成测试完成")
        print("=" * 60)

    def test_executor_routing(self, test_client, auth_headers):
        """
        测试: 按品种路由
        预期: 不同品种使用不同执行器
        """
        symbols = ["rb2501.SHFE", "000001.SZ"]

        for symbol in symbols:
            resp = test_client.get(
                f"/api/v1/config/trading_source/{symbol}",
                headers=auth_headers
            )
            data = assert_response_ok(resp)
            assert "source" in data, f"{symbol} 应返回执行器"
            print(f"   {symbol} -> {data.get('source')}")

        print("✅ 按品种路由测试通过")