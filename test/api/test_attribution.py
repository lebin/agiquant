#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_attribution.py

#!/usr/bin/env python3
"""
归因分析 API 测试

覆盖功能：
1. 完整归因报告
2. 按品种归因
3. 按信号类型归因
4. 按多空方向归因
5. Brinson归因（资产配置/择股/交互效应）
"""

import json
import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestAttributionAPI:
    """归因分析 API 测试"""

    def test_attribution_report(self, test_client, auth_headers):
        """
        测试: 获取完整归因报告
        预期: 返回完整归因数据
        """
        response = test_client.get(
            "/api/v1/attribution/report?start_date=2025-01-01&end_date=2025-12-31",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "by_symbol" in data or "by_signal_type" in data or "by_direction" in data, "应包含归因维度"
        print(f"✅ 获取归因报告成功")

    def test_attribution_by_symbol(self, test_client, auth_headers):
        """
        测试: 按品种归因
        预期: 返回各品种的归因数据
        """
        response = test_client.get(
            "/api/v1/attribution/by_symbol?start_date=2025-01-01&end_date=2025-12-31",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        # 可能返回列表或字典
        if isinstance(data, list):
            for item in data:
                assert "symbol" in item or "trade_count" in item, "应包含品种或交易数据"
        print(f"✅ 按品种归因成功: {len(data) if isinstance(data, list) else '有数据'}")

    def test_attribution_by_signal_type(self, test_client, auth_headers):
        """
        测试: 按信号类型归因
        预期: 返回各信号类型的归因数据
        """
        response = test_client.get(
            "/api/v1/attribution/by_signal_type?start_date=2025-01-01&end_date=2025-12-31",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        print(f"✅ 按信号类型归因成功")

    def test_attribution_by_direction(self, test_client, auth_headers):
        """
        测试: 按多空方向归因
        预期: 返回多头/空头的归因数据
        """
        response = test_client.get(
            "/api/v1/attribution/by_direction?start_date=2025-01-01&end_date=2025-12-31",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        print(f"✅ 按方向归因成功")

    def test_brinson_attribution(self, test_client, auth_headers):
        """
        测试: Brinson归因分析
        预期: 返回三维归因结果（配置效应/择股效应/交互效应）
        """
        portfolio_weights = json.dumps({"A": 0.4, "B": 0.3, "C": 0.3})
        benchmark_weights = json.dumps({"A": 0.3, "B": 0.3, "C": 0.4})

        response = test_client.get(
            f"/api/v1/attribution/brinson"
            f"?portfolio_weights={portfolio_weights}"
            f"&benchmark_weights={benchmark_weights}"
            f"&start_date=2025-01-01&end_date=2025-12-31",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "total_excess" in data, "应包含总超额收益"
        assert "allocation_effect" in data, "应包含资产配置效应"
        assert "selection_effect" in data, "应包含择股效应"
        assert "interaction_effect" in data, "应包含交互效应"
        print(f"✅ Brinson归因成功: total_excess={data.get('total_excess')}")

    def test_attribution_by_symbol_empty_data(self, test_client, auth_headers):
        """
        测试: 按品种归因 - 空数据
        预期: 正确处理空数据
        """
        response = test_client.get(
            "/api/v1/attribution/by_symbol",
            headers=auth_headers
        )
        # 可能返回空列表或空字典
        data = assert_response_ok(response)
        print("✅ 空数据处理正确")