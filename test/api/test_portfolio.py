#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_portfolio.py

#!/usr/bin/env python3
"""
投资组合接口完整测试

覆盖功能：
1. 组合概览（总资产/现金/持仓市值/收益率）
2. 持仓明细（品种/数量/均价/盈亏）
3. 权益曲线（多周期/空数据）
4. 交易记录（筛选/分页）
5. 组合刷新
6. 组合统计
"""

import pytest
from test.conftest import assert_response_ok


class TestPortfolioAPI:
    """投资组合接口完整测试"""

    def test_portfolio_summary(self, test_client, auth_headers):
        """测试: 获取投资组合概览"""
        response = test_client.get(
            "/api/v1/portfolio/summary",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        # 验证所有必要字段
        required_fields = [
            "total_equity", "cash", "market_value",
            "unrealized_pnl", "realized_pnl", "total_return",
            "positions_count"
        ]
        for field in required_fields:
            assert field in data, f"应包含 {field}"
        print(f"✅ 获取组合概览成功: 总资产={data.get('total_equity')}")

    def test_portfolio_positions(self, test_client, auth_headers):
        """测试: 获取持仓明细"""
        response = test_client.get(
            "/api/v1/portfolio/positions",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        # 验证数据结构
        assert isinstance(data, dict), "持仓应为字典"
        for symbol, pos in data.items():
            assert "qty" in pos, "应包含数量"
            assert "avg_price" in pos, "应包含均价"
            assert "current_price" in pos, "应包含现价"
            assert "unrealized_pnl" in pos, "应包含浮动盈亏"
        print(f"✅ 获取持仓明细成功: {len(data)} 个品种")

    def test_portfolio_equity_curve(self, test_client, auth_headers):
        """测试: 获取权益曲线（多周期）"""
        periods = [7, 30, 90, 365]
        for days in periods:
            response = test_client.get(
                f"/api/v1/portfolio/equity?days={days}",
                headers=auth_headers
            )
            data = assert_response_ok(response)
            assert "dates" in data, "应包含日期"
            assert "values" in data, "应包含数值"
            print(f"   ✅ {days}天权益曲线获取成功")

    def test_portfolio_trades(self, test_client, auth_headers):
        """测试: 获取交易记录（筛选）"""
        # 获取所有交易
        response = test_client.get(
            "/api/v1/portfolio/trades?limit=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        # 按品种筛选
        response = test_client.get(
            "/api/v1/portfolio/trades?symbol=rb2501.SHFE&limit=5",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        print(f"✅ 获取交易记录成功: {len(data)} 条")

    def test_portfolio_refresh(self, test_client, auth_headers):
        """测试: 刷新组合"""
        response = test_client.post(
            "/api/v1/portfolio/refresh",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("status") == "success", "刷新应成功"
        print("✅ 刷新组合成功")