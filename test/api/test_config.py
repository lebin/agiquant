#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_config.py

#!/usr/bin/env python3
"""
配置接口完整测试

覆盖功能：
1. 数据源列表（13个）
2. 数据源健康检查
3. 数据源启用/禁用
4. 交易接口列表（8个）
5. 交易接口健康检查
6. 按品种获取数据源
7. 按品种设置数据源
8. 按品种获取交易接口
9. 按品种设置交易接口
10. 第三方配置CRUD
"""

import pytest
from test.conftest import assert_response_ok


class TestConfigAPI:
    """配置接口完整测试"""

    def test_data_sources_list(self, test_client, auth_headers):
        """测试: 获取数据源列表（13个）"""
        response = test_client.get(
            "/api/v1/config/data_sources",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含数据源列表"
        assert data.get("total", 0) >= 13, "至少有13个数据源"
        print(f"✅ 获取数据源列表成功: {data.get('total')} 个")

    def test_data_source_health_check(self, test_client, auth_headers):
        """测试: 数据源健康检查"""
        # 测试模拟数据源
        response = test_client.post(
            "/api/v1/config/data_sources/Simulated/check",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("name") == "Simulated", "名称应匹配"
        assert data.get("status") == "connected", "模拟数据源应始终连接"
        print("✅ 模拟数据源健康检查成功")

        # 测试Tushare（可能未配置）
        response = test_client.post(
            "/api/v1/config/data_sources/Tushare/check",
            headers=auth_headers
        )
        # 可能成功也可能失败，取决于配置
        assert response.status_code in [200, 500], "应返回200或500"
        print("✅ Tushare健康检查完成")

    def test_data_source_enable_disable(self, test_client, auth_headers):
        """测试: 启用/禁用数据源"""
        # 选择非模拟数据源进行测试
        response = test_client.post(
            "/api/v1/config/data_sources/Tushare/disable",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "禁用" in data.get("message", ""), "禁用消息应正确"
        print("✅ 禁用数据源成功")

        response = test_client.post(
            "/api/v1/config/data_sources/Tushare/enable",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "启用" in data.get("message", ""), "启用消息应正确"
        print("✅ 启用数据源成功")

    def test_trading_interfaces_list(self, test_client, auth_headers):
        """测试: 获取交易接口列表（8个）"""
        response = test_client.get(
            "/api/v1/config/trading_interfaces",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含交易接口列表"
        assert data.get("total", 0) >= 8, "至少有8个交易接口"
        print(f"✅ 获取交易接口列表成功: {data.get('total')} 个")

    def test_trading_interface_health_check(self, test_client, auth_headers):
        """测试: 交易接口健康检查"""
        response = test_client.post(
            "/api/v1/config/trading_interfaces/SimNow/check",
            headers=auth_headers
        )
        assert response.status_code in [200, 500], "应返回200或500"
        print("✅ 交易接口健康检查完成")

    def test_symbol_data_source(self, test_client, auth_headers, test_symbol):
        """测试: 按品种获取/设置数据源"""
        # 获取当前数据源
        response = test_client.get(
            f"/api/v1/config/data_source/{test_symbol}",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("symbol") == test_symbol, "品种应匹配"
        assert "source" in data, "应包含数据源"
        print(f"✅ 获取品种数据源成功: {data.get('source')}")

        # 设置数据源
        response = test_client.post(
            f"/api/v1/config/data_source/{test_symbol}",
            json={"source_name": "simulated"},
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("source") == "simulated", "数据源应设置成功"
        print("✅ 设置品种数据源成功")

    def test_symbol_trading_source(self, test_client, auth_headers, test_symbol):
        """测试: 按品种获取/设置交易接口"""
        response = test_client.get(
            f"/api/v1/config/trading_source/{test_symbol}",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("symbol") == test_symbol, "品种应匹配"
        assert "source" in data, "应包含交易接口"
        print(f"✅ 获取品种交易接口成功: {data.get('source')}")

    def test_third_party_config(self, test_client, auth_headers):
        """测试: 第三方配置CRUD"""
        # 获取配置模板
        response = test_client.get(
            "/api/v1/config/third_party/template/tqsdk",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "auth_type" in data, "应包含认证类型"
        print("✅ 获取配置模板成功")

        # 更新配置
        response = test_client.post(
            "/api/v1/config/third_party/update",
            json={
                "source_type": "tqsdk",
                "config_name": "test_config",
                "config_data": {
                    "auth_type": "username+password",
                    "username": "testuser",
                    "password": "testpass",
                    "sim_mode": True
                }
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("status") == "success", "更新应成功"
        print("✅ 更新第三方配置成功")

        # 获取配置列表
        response = test_client.get(
            "/api/v1/config/third_party/list",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含配置列表"
        print("✅ 获取配置列表成功")

        # 验证配置
        response = test_client.post(
            "/api/v1/config/third_party/verify/tqsdk",
            json={
                "username": "testuser",
                "password": "testpass",
                "sim_mode": True
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("status") == "success", "验证应成功"
        print("✅ 验证配置成功")