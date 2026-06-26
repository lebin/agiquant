#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/conftest.py

"""
AgiQuant 测试配置和 Fixtures

提供所有测试共用的：
1. 测试客户端（FastAPI TestClient）
2. 认证 headers（JWT Token）
3. 测试数据（品种、订单、日期等）
4. 数据库 fixtures（临时数据库）
5. Mock 数据源和执行器

使用方法：
    pytest test/ -v
"""

import os
import sys
import pytest
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ============================================================
# 测试数据常量
# ============================================================

TEST_ADMIN = {
    "username": "admin",
    "password": "123456"
}

TEST_USER = {
    "username": "testuser",
    "password": "testpass123"
}

TEST_SYMBOLS = {
    "futures": "rb2501.SHFE",
    "stock": "000001.SZ",
    "fund": "510050.SSE",
    "index": "zs_000001"
}

TEST_DATE_RANGE = {
    "start_date": "2025-01-01",
    "end_date": "2025-12-31"
}

TEST_ORDER_DATA = {
    "account_id": "test_account",
    "symbol": "rb2501.SHFE",
    "side": "buy",
    "type": "limit",
    "quantity": 10,
    "price": 3500.0
}

TEST_STRATEGY_DATA = {
    "name": "测试策略实例",
    "strategy_code": "s01_trend_follow",
    "symbols": ["rb2501.SHFE"],
    "parameters": {"fast": 10, "slow": 30},
    "initial_capital": 100000.0,
    "description": "用于测试的策略实例"
}


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture(scope="session")
def test_client():
    """
    创建测试客户端（会话级别）

    使用内存数据库，所有测试共享同一个客户端。
    测试完成后自动关闭。
    """
    # 设置测试环境变量
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ["AITRADING_MASTER_KEY"] = "test_master_key_for_testing"

    # 确保 Django 配置允许在 async 上下文中使用同步 ORM
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "src.admin.config.settings")
    os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"

    # 导入应用（延迟导入，确保环境变量已设置）
    from src.main import app

    # 初始化数据库
    from src.core.storage.database import db_manager
    db_manager.create_tables()

    client = TestClient(app)
    yield client

    # 清理
    try:
        db_manager.drop_tables()
    except Exception:
        pass


@pytest.fixture
def auth_headers(test_client):
    """
    获取认证 headers

    使用测试管理员账号登录，返回包含 JWT Token 的 headers。
    """
    response = test_client.post(
        "/api/auth/login",
        json=TEST_ADMIN
    )
    assert response.status_code == 200
    data = response.json()
    token = data.get("token")
    assert token is not None

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_symbol():
    """返回测试用品种代码"""
    return TEST_SYMBOLS["futures"]


@pytest.fixture
def test_date_range():
    """返回测试用日期范围"""
    return TEST_DATE_RANGE


@pytest.fixture
def test_order_data():
    """返回测试用订单数据"""
    return TEST_ORDER_DATA.copy()


@pytest.fixture
def test_strategy_data():
    """返回测试用策略实例数据"""
    return TEST_STRATEGY_DATA.copy()


@pytest.fixture
def temp_db():
    """
    临时数据库 fixture

    每个测试使用独立的临时数据库，测试结束后自动删除。
    """
    temp_file = tempfile.mktemp(suffix=".db")
    os.environ["DATABASE_URL"] = f"sqlite:///{temp_file}"

    from src.core.storage.database import db_manager
    db_manager.create_tables()

    yield db_manager

    # 清理
    db_manager.drop_tables()
    if os.path.exists(temp_file):
        os.remove(temp_file)


@pytest.fixture
def mock_data_source():
    """
    Mock 数据源

    模拟数据源的行为，用于测试不依赖真实数据源的场景。
    """
    with patch("src.core.data.data_source_factory.data_source_factory.get_data_source") as mock:
        mock_ds = MagicMock()
        mock_ds.get_history.return_value = _create_mock_kline_data()
        mock_ds.get_full_tick.return_value = _create_mock_tick_data()
        mock_ds.check_health.return_value = True
        mock.return_value = mock_ds
        yield mock_ds


@pytest.fixture
def mock_executor():
    """
    Mock 交易执行器

    模拟交易执行器的行为，用于测试不依赖真实交易接口的场景。
    """
    with patch("src.core.execution.executor_factory.executor_factory.get_executor") as mock:
        mock_exec = MagicMock()
        mock_exec.order_stock.return_value = {
            "order_id": "MOCK_ORDER_001",
            "status": "submitted",
            "symbol": "rb2501.SHFE",
            "order_volume": 10,
            "price": 3500.0
        }
        mock_exec.cancel_order.return_value = True
        mock_exec.get_positions.return_value = _create_mock_positions_data()
        mock.return_value = mock_exec
        yield mock_exec


@pytest.fixture
def mock_db():
    """
    Mock 数据库

    模拟数据库操作，用于单元测试。
    """
    with patch("src.core.storage.database.db_manager") as mock:
        yield mock


# ============================================================
# 辅助函数
# ============================================================

def assert_response_ok(response, expected_status: int = 200):
    """
    断言响应成功

    Args:
        response: HTTP 响应
        expected_status: 期望的状态码

    Returns:
        响应数据（JSON 解析后）
    """
    assert response.status_code == expected_status, f"状态码应为 {expected_status}，实际为 {response.status_code}"
    data = response.json()
    return data


def assert_response_error(response, expected_status: int):
    """
    断言响应错误

    Args:
        response: HTTP 响应
        expected_status: 期望的错误状态码
    """
    assert response.status_code == expected_status, f"状态码应为 {expected_status}，实际为 {response.status_code}"
    return response.json()


def create_test_strategy(test_client, auth_headers):
    """
    创建测试用策略实例

    Returns:
        策略实例 ID
    """
    response = test_client.post(
        "/api/v1/strategy/instances",
        json=TEST_STRATEGY_DATA,
        headers=auth_headers
    )
    if response.status_code != 200:
        return None
    data = response.json()
    return data.get("id")


def _create_mock_kline_data():
    """创建 Mock K 线数据"""
    import pandas as pd
    import numpy as np

    dates = pd.date_range("2025-01-01", periods=50, freq="D")
    return pd.DataFrame({
        "open": np.random.randn(50) * 10 + 100,
        "high": np.random.randn(50) * 10 + 105,
        "low": np.random.randn(50) * 10 + 95,
        "close": np.random.randn(50) * 10 + 100,
        "volume": np.random.randint(1000, 10000, 50)
    }, index=dates)


def _create_mock_tick_data():
    """创建 Mock Tick 数据"""
    return {
        "rb2501.SHFE": {
            "symbol": "rb2501.SHFE",
            "last_price": 3850.0,
            "bid_price": 3849.0,
            "ask_price": 3851.0,
            "volume": 125000,
            "high": 3860.0,
            "low": 3840.0,
            "open": 3850.0,
            "close": 3850.0,
            "timestamp": "2025-01-01T10:30:00"
        }
    }


def _create_mock_positions_data():
    """创建 Mock 持仓数据"""
    import pandas as pd
    return pd.DataFrame({
        "symbol": ["rb2501.SHFE"],
        "quantity": [10],
        "avg_price": [3850.0],
        "market_price": [3860.0],
        "unrealized_pnl": [100.0]
    })


# ============================================================
# Pytest 配置
# ============================================================

def pytest_configure(config):
    """Pytest 配置钩子"""
    config.addinivalue_line(
        "markers",
        "p0: 核心功能测试（必须全部通过）"
    )
    config.addinivalue_line(
        "markers",
        "p1: 重要功能测试"
    )
    config.addinivalue_line(
        "markers",
        "p2: 增强功能测试"
    )
    config.addinivalue_line(
        "markers",
        "slow: 慢速测试"
    )
    config.addinivalue_line(
        "markers",
        "integration: 集成测试"
    )
    config.addinivalue_line(
        "markers",
        "security: 安全测试"
    )
    config.addinivalue_line(
        "markers",
        "performance: 性能测试"
    )
    config.addinivalue_line(
        "markers",
        "api: API 接口测试"
    )
    config.addinivalue_line(
        "markers",
        "unit: 单元测试"
    )
    config.addinivalue_line(
        "markers",
        "cli: 命令行测试"
    )