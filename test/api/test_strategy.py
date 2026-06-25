#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/api/test_strategy.py

"""
策略接口测试

测试内容：
1. 策略列表查询
2. 策略插件列表
3. 策略启动/停止
4. 策略实例 CRUD
5. 自定义策略保存/验证/部署
"""

import pytest
from test.conftest import assert_response_ok, assert_response_error, create_test_strategy


class TestStrategyAPI:
    """策略接口测试类"""

    def test_strategy_list(self, test_client, auth_headers):
        """
        测试: 获取策略列表
        预期: 返回20个内置策略
        """
        response = test_client.get(
            "/api/v1/strategy/list?page=1&page_size=20",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "items" in data, "应包含策略列表"
        assert "total" in data, "应包含总数"
        assert data.get("total") >= 20, "至少有20个内置策略"
        print(f"✅ 获取策略列表成功: {data.get('total')} 个")

    def test_strategy_plugins(self, test_client, auth_headers):
        """
        测试: 获取策略插件列表
        预期: 返回所有可用插件
        """
        response = test_client.get(
            "/api/v1/strategy/plugins",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert isinstance(data, list), "插件列表应为数组"
        assert len(data) >= 20, "至少有20个插件"
        print(f"✅ 获取策略插件成功: {len(data)} 个")

    def test_strategy_status(self, test_client, auth_headers):
        """
        测试: 获取策略状态
        预期: 返回策略状态信息
        """
        # 使用第一个策略
        response = test_client.get(
            "/api/v1/strategy/s01_trend_follow/status",
            headers=auth_headers
        )
        data = assert_response_ok(response)

        assert "status" in data, "应包含状态"
        print(f"✅ 获取策略状态成功: {data.get('status')}")

    def test_strategy_start_stop(self, test_client, auth_headers):
        """
        测试: 策略启动和停止
        预期: 状态切换成功
        """
        strategy_id = "s01_trend_follow"

        # 停止策略
        stop_resp = test_client.post(
            f"/api/v1/strategy/{strategy_id}/stop",
            headers=auth_headers
        )
        assert_response_ok(stop_resp)

        # 启动策略
        start_resp = test_client.post(
            f"/api/v1/strategy/{strategy_id}/start",
            headers=auth_headers
        )
        data = assert_response_ok(start_resp)
        assert data.get("status") == "success", "启动应成功"
        print(f"✅ 策略启动成功: {strategy_id}")

    def test_strategy_instance_crud(self, test_client, auth_headers, test_strategy_data):
        """
        测试: 策略实例 CRUD
        预期: 创建/查询/更新/删除均成功
        """
        # 1. 创建
        create_resp = test_client.post(
            "/api/v1/strategy/instances",
            json=test_strategy_data,
            headers=auth_headers
        )
        create_data = assert_response_ok(create_resp, 200)
        instance_id = create_data.get("id")
        assert instance_id is not None, "应返回实例ID"
        print(f"   ✅ 创建实例成功: {instance_id}")

        # 2. 查询列表
        list_resp = test_client.get(
            "/api/v1/strategy/instances?page=1&page_size=10",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        assert "items" in list_data, "应包含实例列表"
        print(f"   ✅ 查询实例列表成功: {list_data.get('total')} 个")

        # 3. 查询详情
        detail_resp = test_client.get(
            f"/api/v1/strategy/instances/{instance_id}",
            headers=auth_headers
        )
        detail_data = assert_response_ok(detail_resp)
        assert detail_data.get("name") == test_strategy_data["name"], "实例名称应匹配"
        print(f"   ✅ 查询实例详情成功")

        # 4. 激活
        activate_resp = test_client.post(
            f"/api/v1/strategy/instances/{instance_id}/activate",
            headers=auth_headers
        )
        assert_response_ok(activate_resp)
        print(f"   ✅ 激活实例成功")

        # 5. 更新
        update_resp = test_client.put(
            f"/api/v1/strategy/instances/{instance_id}",
            json={"name": "更新后的策略名称", "version": 1},
            headers=auth_headers
        )
        assert_response_ok(update_resp)
        print(f"   ✅ 更新实例成功")

        # 6. 停用
        deactivate_resp = test_client.post(
            f"/api/v1/strategy/instances/{instance_id}/deactivate",
            headers=auth_headers
        )
        assert_response_ok(deactivate_resp)
        print(f"   ✅ 停用实例成功")

        # 7. 删除
        delete_resp = test_client.delete(
            f"/api/v1/strategy/instances/{instance_id}",
            headers=auth_headers
        )
        assert_response_ok(delete_resp)
        print(f"   ✅ 删除实例成功")

    def test_custom_strategy_save_verify_deploy(self, test_client, auth_headers):
        """
        测试: 自定义策略保存/验证/部署
        预期: 完整流程成功
        """
        test_code = '''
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

        # 1. 保存
        save_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "测试自定义策略",
                "description": "用于测试的自定义策略",
                "code": test_code
            },
            headers=auth_headers
        )
        save_data = assert_response_ok(save_resp)
        strategy_id = save_data.get("id")
        assert strategy_id is not None, "应返回策略ID"
        print(f"   ✅ 保存自定义策略成功: {strategy_id}")

        # 2. 验证
        verify_resp = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/verify",
            headers=auth_headers
        )
        verify_data = assert_response_ok(verify_resp)
        assert verify_data.get("valid") is True, "策略应验证通过"
        print(f"   ✅ 验证策略成功")

        # 3. 部署
        deploy_resp = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/deploy?environment=sim",
            headers=auth_headers
        )
        deploy_data = assert_response_ok(deploy_resp)
        assert deploy_data.get("status") == "active", "策略应部署成功"
        print(f"   ✅ 部署策略成功")

        # 4. 列表查询
        list_resp = test_client.get(
            "/api/v1/custom_strategy/list",
            headers=auth_headers
        )
        list_data = assert_response_ok(list_resp)
        assert "items" in list_data, "应包含策略列表"
        print(f"   ✅ 查询自定义策略列表成功")

        # 5. 卸载
        undeploy_resp = test_client.post(
            f"/api/v1/custom_strategy/{strategy_id}/undeploy",
            headers=auth_headers
        )
        assert_response_ok(undeploy_resp)
        print(f"   ✅ 卸载策略成功")

        # 6. 删除
        delete_resp = test_client.delete(
            f"/api/v1/custom_strategy/{strategy_id}",
            headers=auth_headers
        )
        assert_response_ok(delete_resp)
        print(f"   ✅ 删除自定义策略成功")

    def test_custom_strategy_security_check(self, test_client, auth_headers):
        """
        测试: 自定义策略安全检查
        预期: 包含危险模块的策略被拒绝
        """
        # 包含 os 模块的危险代码
        dangerous_code = '''
from src.core.strategy.base_strategy import BaseStrategy
import os

class DangerousStrategy(BaseStrategy):
    STRATEGY_ID = "dangerous_strategy"

    def on_bar(self, bar):
        os.system("rm -rf /")
        return None
'''

        save_resp = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "危险策略",
                "description": "包含危险代码",
                "code": dangerous_code
            },
            headers=auth_headers
        )
        # 应返回错误
        assert save_resp.status_code == 400, "危险代码应被拒绝"
        error_data = save_resp.json()
        assert "安全检查未通过" in error_data.get("detail", ""), "应提示安全检查失败"
        print(f"   ✅ 危险代码被正确拦截")