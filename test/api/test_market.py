#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_market.py

"""
行情接口测试

测试内容：
1. 品种列表查询
2. 品种搜索
3. 品种统计
4. K线数据查询（各周期）
5. Tick数据查询
6. 分时图数据
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestMarketAPI:
    """行情接口测试类"""

    def test_symbol_list(self, test_client, auth_headers):
        """
        测试: 获取品种列表
        预期: 返回品种列表（分页）
        """
        response = test_client.get(
            "/api/v1/symbol/list?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含品种列表"
        assert "total" in data, "应包含总数"
        assert "page" in data, "应包含页码"
        assert "page_size" in data, "应包含每页数量"
        print(f"✅ 获取品种列表成功: 共 {data.get('total')} 个品种")

    def test_symbol_list_with_filter(self, test_client, auth_headers):
        """
        测试: 按市场过滤品种列表
        预期: 返回指定市场的品种
        """
        response = test_client.get(
            "/api/v1/symbol/list?market=futures&page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含品种列表"
        # 验证所有品种都是期货
        for item in data.get("items", []):
            assert item.get("market") == "futures", "所有品种应为期货"
        print(f"✅ 过滤期货品种成功")

    def test_symbol_search(self, test_client, auth_headers):
        """
        测试: 搜索品种
        预期: 返回匹配的品种
        """
        response = test_client.get(
            "/api/v1/symbol/search?q=rb&limit=5",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含搜索结果"
        assert "count" in data, "应包含数量"
        print(f"✅ 搜索品种成功: 找到 {data.get('count')} 个")

    def test_symbol_stats(self, test_client, auth_headers):
        """
        测试: 获取品种统计
        预期: 返回各市场品种数量
        """
        response = test_client.get("/api/v1/symbol/stats", headers=auth_headers)
        data = assert_response_ok(response)

        assert "total" in data, "应包含总数"
        assert "by_market" in data, "应包含按市场统计"
        print(f"✅ 获取品种统计成功: 共 {data.get('total')} 个品种")

    def test_kline_data_1d(self, test_client, auth_headers, test_symbol):
        """
        测试: 获取日线K线数据
        预期: 返回日线K线数据
        """
        response = test_client.get(
            f"/api/v1/market/kline/{test_symbol}?period=1d&limit=50",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("symbol") == test_symbol, "品种代码应匹配"
        assert data.get("period") == "1d", "周期应为 1d"
        assert "data" in data, "应包含K线数据"
        assert isinstance(data.get("data"), list), "K线数据应为列表"
        print(f"✅ 获取日线K线成功: {len(data.get('data', []))} 条")

    def test_kline_data_multiple_periods(self, test_client, auth_headers, test_symbol):
        """
        测试: 多周期K线数据
        预期: 各周期均能正常返回
        """
        periods = ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w", "1M"]

        for period in periods:
            response = test_client.get(
                f"/api/v1/market/kline/{test_symbol}?period={period}&limit=20",
                headers=auth_headers
            )
            data = assert_response_ok(response)
            assert data.get("period") == period, f"周期应为 {period}"
            print(f"   ✅ {period} K线数据获取成功")

    def test_kline_data_with_date_range(self, test_client, auth_headers, test_symbol, test_date_range):
        """
        测试: 按日期范围获取K线数据
        预期: 返回指定日期范围的K线数据
        """
        response = test_client.get(
            f"/api/v1/market/kline/{test_symbol}?period=1d&limit=100&"
            f"start_date={test_date_range['start_date']}&end_date={test_date_range['end_date']}",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "data" in data, "应包含K线数据"
        print(f"✅ 日期范围查询成功: {len(data.get('data', []))} 条")

    def test_kline_data_invalid_period(self, test_client, auth_headers, test_symbol):
        """
        测试: 无效的K线周期
        预期: 返回 400 错误
        """
        response = test_client.get(
            f"/api/v1/market/kline/{test_symbol}?period=invalid",
            headers=auth_headers
        )
        assert_response_error(response, 400)
        print("✅ 无效周期被拒绝")

    def test_tick_data(self, test_client, auth_headers, test_symbol):
        """
        测试: 获取Tick数据
        预期: 返回实时行情数据
        """
        response = test_client.get(
            f"/api/v1/market/tick/{test_symbol}",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("symbol") == test_symbol, "品种代码应匹配"
        assert "price" in data or "last_price" in data, "应包含价格数据"
        print(f"✅ Tick数据获取成功: {data.get('symbol')}")

    def test_intraday_data(self, test_client, auth_headers, test_symbol):
        """
        测试: 获取分时图数据
        预期: 返回分时价格数据
        """
        response = test_client.get(
            f"/api/v1/market/intraday/{test_symbol}",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "data" in data, "应包含分时数据"
        assert isinstance(data.get("data"), list), "分时数据应为列表"
        print(f"✅ 分时图数据获取成功: {len(data.get('data', []))} 条")