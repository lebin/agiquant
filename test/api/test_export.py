#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_export.py

#!/usr/bin/env python3
"""
策略导出接口完整测试

覆盖功能：
1. 导出JSON格式
2. 导出Backtrader格式
3. 导出vnpy格式
4. 导出miniQMT格式
5. 批量导出（ZIP）
"""

import json
import zipfile
import io
import pytest
from test.conftest import assert_response_ok, create_test_strategy


class TestExportAPI:
    """策略导出接口测试"""

    def test_export_json(self, test_client, auth_headers):
        """测试: 导出JSON格式"""
        # 先创建策略实例
        instance_id = create_test_strategy(test_client, auth_headers)
        if not instance_id:
            pytest.skip("无法创建策略实例")

        response = test_client.post(
            "/api/v1/export/strategy",
            json={
                "strategy_id": "s01_trend_follow",
                "format": "json",
                "include_code": True,
                "include_params": True
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "id" in data, "应包含策略ID"
        assert "name" in data, "应包含策略名称"
        assert "parameters" in data, "应包含参数"
        print("✅ 导出JSON成功")

    def test_export_backtrader(self, test_client, auth_headers):
        """测试: 导出Backtrader格式"""
        response = test_client.post(
            "/api/v1/export/strategy",
            json={
                "strategy_id": "s01_trend_follow",
                "format": "backtrader",
                "include_code": True,
                "include_params": True
            },
            headers=auth_headers
        )
        # 返回的是文本文件
        assert response.status_code == 200, "导出应成功"
        content = response.text
        assert "backtrader" in content.lower(), "应包含backtrader"
        assert "Strategy" in content, "应包含Strategy类"
        print("✅ 导出Backtrader格式成功")

    def test_export_vnpy(self, test_client, auth_headers):
        """测试: 导出vnpy格式"""
        response = test_client.post(
            "/api/v1/export/strategy",
            json={
                "strategy_id": "s01_trend_follow",
                "format": "vnpy",
                "include_code": True,
                "include_params": True
            },
            headers=auth_headers
        )
        assert response.status_code == 200, "导出应成功"
        content = response.text
        assert "vnpy" in content.lower(), "应包含vnpy"
        assert "CtaTemplate" in content, "应包含CtaTemplate"
        print("✅ 导出vnpy格式成功")

    def test_export_miniqmt(self, test_client, auth_headers):
        """测试: 导出miniQMT格式"""
        response = test_client.post(
            "/api/v1/export/strategy",
            json={
                "strategy_id": "s01_trend_follow",
                "format": "miniqmt",
                "include_code": True,
                "include_params": True
            },
            headers=auth_headers
        )
        assert response.status_code == 200, "导出应成功"
        content = response.text
        assert "#coding:gbk" in content, "应包含GBK编码声明"
        assert "backtesting" in content.lower(), "应包含backtesting"
        print("✅ 导出miniQMT格式成功")

    def test_export_batch(self, test_client, auth_headers):
        """测试: 批量导出ZIP"""
        response = test_client.post(
            "/api/v1/export/batch?format=json",
            json=["s01_trend_follow", "s02_trend_reversal"],
            headers=auth_headers
        )
        assert response.status_code == 200, "导出应成功"
        assert response.headers.get("content-type") == "application/zip", "应为ZIP文件"

        # 验证ZIP内容
        zip_data = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_data, 'r') as zf:
            files = zf.namelist()
            assert len(files) == 2, "应包含2个文件"
            for f in files:
                assert f.endswith(".json"), "应为JSON文件"
        print("✅ 批量导出成功")