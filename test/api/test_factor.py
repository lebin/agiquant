#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_factor.py

#!/usr/bin/env python3
"""
因子接口完整测试

覆盖功能：
1. 因子列表（分类/全部）
2. 因子详情
3. 自定义因子注册
4. 因子评估（IC/IR/分组收益/单调性）
5. 技术因子分类查询
6. 基本面因子分类查询
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestFactorAPI:
    """因子接口完整测试"""

    def test_factor_list(self, test_client, auth_headers):
        """测试: 获取因子列表（分类）"""
        # 全部因子
        response = test_client.get(
            "/api/v1/factor/list",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含因子列表"
        assert data.get("total", 0) >= 33, "至少有33个内置因子"
        print(f"✅ 获取因子列表成功: {data.get('total')} 个")

        # 按分类过滤
        for category in ["technical", "fundamental", "custom"]:
            response = test_client.get(
                f"/api/v1/factor/list?category={category}",
                headers=auth_headers
            )
            data = assert_response_ok(response)
            for item in data.get("items", []):
                assert item.get("category") == category, f"分类应为 {category}"
            print(f"   ✅ {category} 因子: {data.get('total')} 个")

    def test_factor_detail(self, test_client, auth_headers):
        """测试: 获取因子详情"""
        # 测试技术因子
        response = test_client.get(
            "/api/v1/factor/RSI",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("name") == "RSI", "名称应匹配"
        assert data.get("category") == "technical", "分类应为技术面"
        print("✅ 获取技术因子详情成功")

        # 测试基本面因子
        response = test_client.get(
            "/api/v1/factor/ROE",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("name") == "ROE", "名称应匹配"
        assert data.get("category") == "fundamental", "分类应为基本面"
        print("✅ 获取基本面因子详情成功")

    def test_factor_evaluate(self, test_client, auth_headers):
        """测试: 因子评估（IC/IR/分组收益）"""
        response = test_client.post(
            "/api/v1/factor/evaluate",
            json={
                "factor_name": "RSI",
                "symbol": "rb2501.SHFE",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "params": {"period": 14},
                "period": 5
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        # 验证评估结果
        assert "ic_rank" in data, "应包含Rank IC"
        assert "ic_pearson" in data, "应包含Pearson IC"
        assert "group_returns" in data, "应包含分组收益"
        assert "is_monotonic" in data, "应包含单调性"
        assert "signal_count" in data, "应包含信号数量"
        print(f"✅ 因子评估完成: Rank IC={data.get('ic_rank')}")

    def test_factor_evaluate_insufficient_data(self, test_client, auth_headers):
        """测试: 因子评估 - 数据不足"""
        response = test_client.post(
            "/api/v1/factor/evaluate",
            json={
                "factor_name": "RSI",
                "symbol": "rb2501.SHFE",
                "start_date": "2025-12-30",
                "end_date": "2025-12-31",
                "params": {"period": 14},
                "period": 5
            },
            headers=auth_headers
        )
        # 应返回成功但数据不足
        data = assert_response_ok(response)
        assert data.get("signal_count", 0) < 10, "数据不足时信号数应很少"
        print("✅ 数据不足时评估正确处理")

    def test_factor_custom_register(self, test_client, auth_headers):
        """测试: 注册自定义因子"""
        response = test_client.post(
            "/api/v1/factor/register",
            json={
                "name": "TEST_FACTOR",
                "category": "custom",
                "description": "测试自定义因子",
                "formula": "def calc(df): return df['close'].pct_change()"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "因子注册成功", "注册消息应正确"
        print(f"✅ 自定义因子注册成功: TEST_FACTOR")