#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_custom_strategy.py

"""
自定义策略 API 测试（策略工坊）

覆盖功能：
1. 保存自定义策略（草稿）
2. 获取策略列表
3. 获取策略源码
4. 删除策略
5. 验证策略语法（AST扫描）
6. 部署策略（热加载）
7. 卸载策略
8. 危险代码拦截
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error


class TestCustomStrategyAPI:
    """自定义策略 API 测试"""

    VALID_STRATEGY_CODE = '''
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class TestStrategy(BaseStrategy):
    STRATEGY_ID = "test_custom_strategy"
    STRATEGY_NAME = "测试自定义策略"

    def get_default_params(self):
        return {"stop_loss": 3}

    def on_bar(self, bar):
        if bar.close > bar.open:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=bar.close,
                confidence=0.8
            )
        return None
'''

    INVALID_STRATEGY_CODE = '''
from src.core.strategy.base_strategy import BaseStrategy

class TestStrategy(BaseStrategy):
    # 缺少 STRATEGY_ID 和 on_bar 方法
    pass
'''

    DANGEROUS_STRATEGY_CODE = '''
from src.core.strategy.base_strategy import BaseStrategy
import os

class DangerousStrategy(BaseStrategy):
    STRATEGY_ID = "dangerous_strategy"

    def on_bar(self, bar):
        os.system("rm -rf /")
        return None
'''

    def test_save_strategy(self, test_client, auth_headers):
        """
        测试: 保存自定义策略（草稿）
        预期: 返回策略ID
        """
        response = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "测试自定义策略",
                "description": "用于测试的自定义策略",
                "code": self.VALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "id" in data, "应返回策略ID"
        assert data.get("status") == "draft", "状态应为草稿"
        print(f"✅ 保存自定义策略成功: {data.get('id')}")

    def test_save_strategy_dangerous_code(self, test_client, auth_headers):
        """
        测试: 保存包含危险模块的策略
        预期: 返回400错误
        """
        response = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "危险策略",
                "description": "包含危险代码",
                "code": self.DANGEROUS_STRATEGY_CODE
            },
            headers=auth_headers
        )
        assert response.status_code == 400, "危险代码应被拒绝"
        error_data = response.json()
        assert "安全检查未通过" in error_data.get("detail", ""), "应提示安全检查失败"
        print("✅ 危险代码被正确拦截")

    def test_save_strategy_syntax_error(self, test_client, auth_headers):
        """
        测试: 保存包含语法错误的策略
        预期: 返回400错误
        """
        code = '''
from src.core.strategy.base_strategy import BaseStrategy

class TestStrategy(BaseStrategy):
    STRATEGY_ID = "test_syntax"

    def on_bar(self, bar
        # 缺少闭合括号
        return None
'''
        response = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "语法错误策略",
                "description": "包含语法错误",
                "code": code
            },
            headers=auth_headers
        )
        assert response.status_code in [400, 500], "语法错误应被捕获"
        print("✅ 语法错误被正确捕获")

    def test_list_custom_strategies(self, test_client, auth_headers):
        """
        测试: 获取自定义策略列表
        预期: 返回策略列表
        """
        response = test_client.get(
            "/api/v1/custom_strategy/list",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert "items" in data, "应包含策略列表"
        print(f"✅ 获取自定义策略列表成功: {len(data.get('items', []))} 条")

    def test_get_strategy_detail(self, test_client, auth_headers):
        """
        测试: 获取策略源码
        预期: 返回策略详情（含源码）
        """
        # 先创建策略
        create_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "详情测试策略",
                "description": "用于获取详情测试",
                "code": self.VALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        strategy_id = create_data.get("id")

        response = test_client.get(
            f"/api/v1/custom_strategy/{strategy_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("id") == strategy_id, "ID应匹配"
        assert data.get("name") == "详情测试策略", "名称应匹配"
        assert "code" in data, "应包含源码"
        assert "BaseStrategy" in data.get("code", ""), "源码应包含策略基类"
        print(f"✅ 获取策略详情成功: {strategy_id}")

    def test_verify_strategy(self, test_client, auth_headers):
        """
        测试: 验证策略语法
        预期: 返回验证结果
        """
        # 先创建策略
        create_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "验证测试策略",
                "description": "用于验证测试",
                "code": self.VALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        strategy_id = create_data.get("id")

        response = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/verify",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("valid") is True, "策略应验证通过"
        assert "message" in data, "应包含消息"
        print(f"✅ 验证策略成功: {data.get('message')}")

    def test_verify_invalid_strategy(self, test_client, auth_headers):
        """
        测试: 验证无效策略
        预期: 返回验证失败
        """
        # 先创建无效策略
        create_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "无效策略",
                "description": "缺少必要方法",
                "code": self.INVALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        strategy_id = create_data.get("id")

        response = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/verify",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("valid") is False, "无效策略应验证失败"
        print(f"✅ 无效策略验证失败: {data.get('message')}")

    def test_deploy_strategy(self, test_client, auth_headers):
        """
        测试: 部署策略（热加载）
        预期: 返回部署成功
        """
        # 先创建并验证策略
        create_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "部署测试策略",
                "description": "用于部署测试",
                "code": self.VALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        strategy_id = create_data.get("id")

        # 验证
        test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/verify",
            headers=auth_headers
        )

        # 部署
        response = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/deploy",
            json={"environment": "sim"},
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert data.get("status") == "active", "状态应为active"
        assert "已部署" in data.get("message", ""), "应包含部署消息"
        print(f"✅ 部署策略成功: {strategy_id}")

    def test_undeploy_strategy(self, test_client, auth_headers):
        """
        测试: 卸载策略
        预期: 返回卸载成功
        """
        # 先创建并部署策略
        create_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "卸载测试策略",
                "description": "用于卸载测试",
                "code": self.VALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        strategy_id = create_data.get("id")

        test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/verify",
            headers=auth_headers
        )
        test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/deploy",
            json={"environment": "sim"},
            headers=auth_headers
        )

        # 卸载
        response = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/undeploy",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "已卸载" in data.get("message", ""), "应包含卸载消息"
        print(f"✅ 卸载策略成功: {strategy_id}")

    def test_delete_custom_strategy(self, test_client, auth_headers):
        """
        测试: 删除自定义策略
        预期: 删除成功
        """
        # 先创建策略
        create_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "删除测试策略",
                "description": "用于删除测试",
                "code": self.VALID_STRATEGY_CODE
            },
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp)
        strategy_id = create_data.get("id")

        # 删除
        response = test_client.delete(
            f"/api/v1/custom_strategy/{strategy_id}",
            headers=auth_headers
        )
        data = assert_response_ok(response)
        assert data.get("message") == "策略已删除", "删除消息应正确"
        print(f"✅ 删除自定义策略成功: {strategy_id}")