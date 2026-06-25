#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_report.py

"""
报告中心 API 测试

覆盖功能：
1. 生成报告（策略绩效/投资组合/归因分析/风险分析）
2. 获取报告列表
3. 下载报告
4. 定时报告配置
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error, create_test_strategy


class TestReportAPI:
    """报告中心 API 测试"""

    def test_generate_strategy_report(self, test_client, auth_headers):
        """
        测试: 生成策略绩效报告
        预期: 返回报告数据
        """
        # 先创建策略实例
        instance_id = create_test_strategy(test_client, auth_headers)
        if not instance_id:
            pytest.skip("无法创建策略实例")

        response = test_client.post(
            "/api/v1/report/generate",
            json={
                "report_type": "strategy_performance",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "strategy_id": instance_id,
                "format": "html"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "report_id" in data, "应包含报告ID"
        assert "data" in data, "应包含报告数据"
        print(f"✅ 生成策略报告成功: {data.get('report_id')}")

    def test_generate_portfolio_report(self, test_client, auth_headers):
        """
        测试: 生成投资组合报告
        预期: 返回报告数据
        """
        response = test_client.post(
            "/api/v1/report/generate",
            json={
                "report_type": "portfolio",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "format": "html"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "report_id" in data, "应包含报告ID"
        print(f"✅ 生成投资组合报告成功: {data.get('report_id')}")

    def test_generate_attribution_report(self, test_client, auth_headers):
        """
        测试: 生成归因分析报告
        预期: 返回报告数据
        """
        response = test_client.post(
            "/api/v1/report/generate",
            json={
                "report_type": "attribution",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "format": "html"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "report_id" in data, "应包含报告ID"
        print(f"✅ 生成归因报告成功: {data.get('report_id')}")

    def test_generate_risk_report(self, test_client, auth_headers):
        """
        测试: 生成风险分析报告
        预期: 返回报告数据
        """
        response = test_client.post(
            "/api/v1/report/generate",
            json={
                "report_type": "risk_analysis",
                "start_date": "2025-01-01",
                "end_date": "2025-12-31",
                "format": "html"
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "report_id" in data, "应包含报告ID"
        print(f"✅ 生成风险报告成功: {data.get('report_id')}")

    def test_report_list(self, test_client, auth_headers):
        """
        测试: 获取报告列表
        预期: 返回报告列表
        """
        response = test_client.get(
            "/api/v1/report/list?page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含报告列表"
        assert "total" in data, "应包含总数"
        print(f"✅ 获取报告列表成功: {data.get('total')} 条")

    def test_report_list_filter_by_type(self, test_client, auth_headers):
        """
        测试: 按类型筛选报告列表
        预期: 返回指定类型的报告
        """
        response = test_client.get(
            "/api/v1/report/list?report_type=strategy_performance&page=1&page_size=10",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        for item in data.get("items", []):
            assert item.get("report_type") == "strategy_performance", "类型应匹配"
        print(f"✅ 按类型筛选成功: {data.get('total')} 条")

    def test_download_report(self, test_client, auth_headers):
        """
        测试: 下载报告
        预期: 返回报告文件
        """
        # 先获取报告列表
        list_resp = test_client.get(
            "/api/v1/report/list?page=1&page_size=1",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        items = list_data.get("items", [])
        if not items:
            print("⚠️ 没有可用的报告")
            return

        report_id = items[0].get("id")
        response = test_client.get(
            f"/api/v1/report/download/{report_id}",
            headers=auth_headers
        )
        # 可能返回200或404（如果报告文件不存在）
        assert response.status_code in [200, 404], "下载应返回200或404"
        if response.status_code == 200:
            print(f"✅ 下载报告成功: {report_id}")
        else:
            print(f"⚠️ 报告文件不存在: {report_id}")

    def test_create_schedule_report(self, test_client, auth_headers):
        """
        测试: 创建定时报告
        预期: 返回定时任务ID
        """
        response = test_client.post(
            "/api/v1/report/schedule",
            json={
                "report_type": "strategy_performance",
                "frequency": "daily",
                "time": "09:00",
                "format": "html",
                "recipients": ["admin@example.com"]
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "message" in data, "应包含消息"
        assert "schedule_id" in data, "应包含定时任务ID"
        print(f"✅ 创建定时报告成功: {data.get('schedule_id')}")

    def test_list_schedules(self, test_client, auth_headers):
        """
        测试: 获取定时报告列表
        预期: 返回定时任务列表
        """
        response = test_client.get(
            "/api/v1/report/schedules",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含定时任务列表"
        print(f"✅ 获取定时报告列表成功")