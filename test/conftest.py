#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/conftest.py

"""
pytest 配置和 fixtures

提供测试所需的基础设施：
1. 测试数据库
2. HTTP 客户端
3. 测试用户
4. 测试数据
"""

import os
import sys
import pytest
import tempfile
import json
from pathlib import Path
from typing import Dict, Any
from fastapi.testclient import TestClient

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.main import app
from src.core.storage.database import db_manager
from src.core.security.encryption import encryption_manager


# ============================================================
# 测试配置
# ============================================================

# 测试数据库 URL（使用临时文件）
TEST_DATABASE_URL = f"sqlite:///{tempfile.mktemp(suffix='.db')}"

# 测试用户
TEST_USER = {
    "username": "testuser",
    "password": "testpass123",
    "email": "test@agiquant.com"
}

TEST_ADMIN = {
    "username": "admin",
    "password": "123456"
}


# ============================================================
# pytest fixtures
# ============================================================

@pytest.fixture(scope="session")
def test_client():
    """创建测试 HTTP 客户端"""
    # 覆盖数据库配置
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    os.environ["AITRADING_MASTER_KEY"] = "test_master_key_for_testing_only"

    # 初始化数据库
    db_manager.create_tables()

    client = TestClient(app)
    yield client

    # 清理
    db_manager.drop_tables()


@pytest.fixture
def auth_headers(test_client):
    """获取认证头"""
    response = test_client.post(
        "/api/auth/login",
        json={
            "username": TEST_ADMIN["username"],
            "password": TEST_ADMIN["password"]
        }
    )
    if response.status_code == 200:
        token = response.json().get("token")
        return {"Authorization": f"Bearer {token}"}
    return {}


@pytest.fixture
def test_symbol():
    """测试用品种代码"""
    return "rb2501.SHFE"


@pytest.fixture
def test_date_range():
    """测试用日期范围"""
    return {
        "start_date": "2025-01-01",
        "end_date": "2025-12-31"
    }


@pytest.fixture
def test_order_data():
    """测试用订单数据"""
    return {
        "symbol": "rb2501.SHFE",
        "side": "buy",
        "type": "limit",
        "quantity": 10,
        "price": 3500.0
    }


@pytest.fixture
def test_strategy_data():
    """测试用策略数据"""
    return {
        "name": "测试策略",
        "strategy_code": "s01_trend_follow",
        "symbols": ["rb2501.SHFE"],
        "parameters": {"stop_loss": 3},
        "initial_capital": 100000.0
    }


# ============================================================
# 测试辅助函数
# ============================================================

def assert_response_ok(response, expected_status=200):
    """断言响应成功"""
    assert response.status_code == expected_status, f"期望 {expected_status}，实际 {response.status_code}"
    return response.json()


def assert_response_error(response, expected_status=400):
    """断言响应错误"""
    assert response.status_code == expected_status, f"期望 {expected_status}，实际 {response.status_code}"
    return response.json()


def create_test_strategy(test_client, auth_headers, data=None):
    """创建测试策略实例"""
    if data is None:
        data = {
            "name": "测试策略",
            "strategy_code": "s01_trend_follow",
            "symbols": ["rb2501.SHFE"],
            "parameters": {"stop_loss": 3},
            "initial_capital": 100000.0
        }
    response = test_client.post(
        "/api/v1/strategy/instances",
        json=data,
        headers=auth_headers
    )
    return response.json().get("id") if response.status_code == 200 else None