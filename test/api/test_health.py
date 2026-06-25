#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_health.py

"""
系统健康检查 API 测试

覆盖功能：
1. 系统整体健康检查
2. 组件状态检查
3. 数据库健康检查
4. 数据源健康检查
5. 交易接口健康检查
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestHealthAPI:
    """健康检查 API 测试"""

    def test_health_check(self, test_client):
        """
        测试: 系统整体健康检查（公开接口）
        预期: 返回系统状态
        """
        response = test_client.get("/api/v1/health/")
        data = assert_response_ok(response)

        assert "status" in data, "应包含状态"
        assert "version" in data, "应包含版本号"
        assert "components" in data, "应包含组件状态"
        assert data.get("version") == "5.3.0", "版本号应匹配"

        print(f"✅ 健康检查通过: status={data.get('status')}, version={data.get('version')}")

    def test_component_status(self, test_client, auth_headers):
        """
        测试: 获取组件状态（需认证）
        预期: 返回详细组件状态
        """
        response = test_client.get(
            "/api/v1/health/components",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "status" in data, "应包含状态"
        assert "components" in data, "应包含组件状态"
        components = data.get("components", {})
        assert "database" in components, "应包含数据库状态"
        assert "websocket" in components, "应包含WebSocket状态"

        print(f"✅ 获取组件状态成功: 数据库={components.get('database', {}).get('status')}")

    def test_database_health(self, test_client, auth_headers):
        """
        测试: 数据库健康检查
        预期: 返回数据库连接状态
        """
        response = test_client.get(
            "/api/v1/health/database",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "status" in data, "应包含状态"
        assert "latency_ms" in data, "应包含延迟"
        print(f"✅ 数据库健康检查: status={data.get('status')}, latency={data.get('latency_ms')}ms")

    def test_data_sources_health(self, test_client, auth_headers):
        """
        测试: 数据源健康检查
        预期: 返回所有数据源状态
        """
        response = test_client.get(
            "/api/v1/health/data-sources",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "status" in data, "应包含状态"
        assert "sources" in data, "应包含数据源列表"
        assert "simulated" in data.get("sources", {}), "应包含模拟数据源"
        print(f"✅ 数据源健康检查: {len(data.get('sources', {}))} 个数据源")

    def test_trading_interfaces_health(self, test_client, auth_headers):
        """
        测试: 交易接口健康检查
        预期: 返回所有交易接口状态
        """
        response = test_client.get(
            "/api/v1/health/trading-interfaces",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "status" in data, "应包含状态"
        assert "interfaces" in data, "应包含交易接口列表"
        print(f"✅ 交易接口健康检查: {len(data.get('interfaces', {}))} 个接口")

    def test_health_check_unauthorized(self, test_client):
        """
        测试: 未授权访问组件状态
        预期: 返回401错误
        """
        response = test_client.get("/api/v1/health/components")
        assert_response_error(response, 401)
        print("✅ 未授权访问被拒绝")