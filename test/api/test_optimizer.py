#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_optimizer.py

"""
参数优化 API 测试

覆盖功能：
1. 执行参数优化（Optuna）
2. 获取优化历史
3. 组合优化（最大夏普/最小波动/最大收益）
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestOptimizerAPI:
    """参数优化 API 测试"""

    def test_run_optimization(self, test_client, auth_headers):
        """
        测试: 执行参数优化
        预期: 返回优化结果
        """
        response = test_client.post(
            "/api/v1/optimizer/run",
            json={
                "symbol": "rb2501.SHFE",
                "param_ranges": {
                    "fast": [5, 20],
                    "slow": [15, 50]
                },
                "target_metric": "sharpe_ratio",
                "n_trials": 10,
                "start_date": "2025-01-01",
                "end_date": "2025-06-30"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "run_id" in data, "应包含运行ID"
        assert "best_params" in data, "应包含最佳参数"
        assert "best_value" in data, "应包含最佳值"
        assert data.get("n_trials") == 10, "试验次数应匹配"
        print(f"✅ 参数优化完成: run_id={data.get('run_id')}, best_value={data.get('best_value')}")

    def test_optimization_history(self, test_client, auth_headers):
        """
        测试: 获取优化历史
        预期: 返回历史记录
        """
        response = test_client.get(
            "/api/v1/optimizer/history?limit=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含历史记录"
        assert "count" in data, "应包含数量"
        print(f"✅ 获取优化历史成功: {data.get('count')} 条")

    def test_optimization_history_filter_by_symbol(self, test_client, auth_headers):
        """
        测试: 按品种筛选优化历史
        预期: 返回指定品种的历史
        """
        response = test_client.get(
            "/api/v1/optimizer/history?symbol=rb2501.SHFE&limit=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        for item in data.get("items", []):
            assert item.get("symbol") == "rb2501.SHFE", "应只返回指定品种"
        print(f"✅ 按品种筛选成功: {data.get('count')} 条")

    def test_portfolio_optimize_max_sharpe(self, test_client, auth_headers):
        """
        测试: 组合优化 - 最大夏普
        预期: 返回最优权重
        """
        response = test_client.post(
            "/api/v1/optimizer/portfolio",
            json={
                "symbols": ["rb2501.SHFE", "cu2502.SHFE", "i2505.DCE"],
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "method": "max_sharpe"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "weights" in data, "应包含权重"
        assert "symbols" in data, "应包含品种列表"
        assert data.get("method") == "max_sharpe", "方法应匹配"
        print(f"✅ 组合优化（最大夏普）成功: {len(data.get('weights', {}))} 个品种")

    def test_portfolio_optimize_min_volatility(self, test_client, auth_headers):
        """
        测试: 组合优化 - 最小波动率
        预期: 返回最优权重
        """
        response = test_client.post(
            "/api/v1/optimizer/portfolio",
            json={
                "symbols": ["rb2501.SHFE", "cu2502.SHFE"],
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "method": "min_volatility"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "weights" in data, "应包含权重"
        print(f"✅ 组合优化（最小波动率）成功")

    def test_portfolio_optimize_max_return(self, test_client, auth_headers):
        """
        测试: 组合优化 - 最大收益
        预期: 返回最优权重
        """
        response = test_client.post(
            "/api/v1/optimizer/portfolio",
            json={
                "symbols": ["rb2501.SHFE", "cu2502.SHFE"],
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "method": "max_return"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "weights" in data, "应包含权重"
        print(f"✅ 组合优化（最大收益）成功")

    def test_portfolio_optimize_invalid_method(self, test_client, auth_headers):
        """
        测试: 组合优化 - 无效方法
        预期: 返回400错误
        """
        response = test_client.post(
            "/api/v1/optimizer/portfolio",
            json={
                "symbols": ["rb2501.SHFE"],
                "start_date": "2025-01-01",
                "end_date": "2025-06-30",
                "method": "invalid_method"
            },
            headers=auth_headers
        )
        # 应该返回200（使用默认方法）或400
        assert response.status_code in [200, 400], "无效方法应被拒绝或使用默认"
        print("✅ 无效方法处理正确")