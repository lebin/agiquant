#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_audit.py

"""
审计日志 API 测试

覆盖功能：
1. 获取审计日志列表（分页/筛选）
2. 获取审计日志详情
3. 导出审计日志（CSV/JSON）
4. 审计日志记录（内部）
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestAuditAPI:
    """审计日志 API 测试"""

    def test_audit_logs_list(self, test_client, auth_headers):
        """
        测试: 获取审计日志列表（分页）
        预期: 返回日志列表
        """
        response = test_client.get(
            "/api/v1/audit/logs?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含日志列表"
        assert "total" in data, "应包含总数"
        assert "page" in data, "应包含页码"
        assert "page_size" in data, "应包含每页数量"
        print(f"✅ 获取审计日志列表成功: {data.get('total')} 条")

    def test_audit_logs_filter_by_user(self, test_client, auth_headers):
        """
        测试: 按用户ID筛选审计日志
        预期: 返回指定用户的日志
        """
        response = test_client.get(
            "/api/v1/audit/logs?user_id=user_001&page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        for item in data.get("items", []):
            assert item.get("user_id") == "user_001", "应只返回指定用户的日志"
        print(f"✅ 按用户筛选成功: {data.get('total')} 条")

    def test_audit_logs_filter_by_action(self, test_client, auth_headers):
        """
        测试: 按操作类型筛选审计日志
        预期: 返回指定操作的日志
        """
        response = test_client.get(
            "/api/v1/audit/logs?action=login&page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        for item in data.get("items", []):
            assert item.get("action") == "login", "应只返回登录操作"
        print(f"✅ 按操作类型筛选成功: {data.get('total')} 条")

    def test_audit_logs_filter_by_date_range(self, test_client, auth_headers):
        """
        测试: 按日期范围筛选审计日志
        预期: 返回指定日期范围的日志
        """
        response = test_client.get(
            "/api/v1/audit/logs?start_date=2025-01-01&end_date=2025-12-31&page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含日志列表"
        print(f"✅ 按日期范围筛选成功: {data.get('total')} 条")

    def test_audit_logs_filter_by_status(self, test_client, auth_headers):
        """
        测试: 按状态筛选审计日志
        预期: 返回指定状态的日志
        """
        response = test_client.get(
            "/api/v1/audit/logs?status=success&page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        for item in data.get("items", []):
            assert item.get("status") == "success", "应只返回成功的操作"
        print(f"✅ 按状态筛选成功: {data.get('total')} 条")

    def test_audit_log_detail(self, test_client, auth_headers):
        """
        测试: 获取审计日志详情
        预期: 返回日志详情
        """
        # 先获取列表
        list_resp = test_client.get(
            "/api/v1/audit/logs?page=1&page_size=1",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        items = list_data.get("items", [])
        if not items:
            print("⚠️ 没有可用的审计日志")
            return

        log_id = items[0].get("id")
        response = test_client.get(
            f"/api/v1/audit/logs/{log_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("id") == log_id, "日志ID应匹配"
        assert "user_id" in data, "应包含用户ID"
        assert "action" in data, "应包含操作类型"
        assert "created_at" in data, "应包含创建时间"
        print(f"✅ 获取审计日志详情成功: {log_id}")

    def test_audit_log_export_csv(self, test_client, auth_headers):
        """
        测试: 导出审计日志为CSV
        预期: 返回CSV文件
        """
        response = test_client.get(
            "/api/v1/audit/export?format=csv",
            headers=auth_headers
        )
        assert response.status_code == 200, "导出应成功"
        assert "text/csv" in response.headers.get("content-type", ""), "应为CSV格式"
        assert "attachment" in response.headers.get("content-disposition", ""), "应为附件下载"
        print("✅ 导出CSV成功")

    def test_audit_log_export_json(self, test_client, auth_headers):
        """
        测试: 导出审计日志为JSON
        预期: 返回JSON文件
        """
        response = test_client.get(
            "/api/v1/audit/export?format=json",
            headers=auth_headers
        )
        assert response.status_code == 200, "导出应成功"
        assert "application/json" in response.headers.get("content-type", ""), "应为JSON格式"
        print("✅ 导出JSON成功")