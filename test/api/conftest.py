#!/usr/bin/env python3
"""AgiQuant API 测试公共 Fixtures — session 级别复用，避免重复初始化"""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# -- 环境配置（测试模式） --
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AITRADING_MASTER_KEY"] = "test_key_for_testing"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "src.admin.config.settings")
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"

# -- 拦截 loguru handler 注册，防止 src.core.utils.logger 重新激活输出 --
# 原理：import hooks 劫持 logger.add() 使其静默
from loguru import logger as _raw_logger
_original_add = _raw_logger.add
_raw_logger.remove()  # 先清理
def _noop_add(*args, **kwargs):
    """静默 add — 返回一个 int id 以保持兼容"""
    return -1
_raw_logger.add = _noop_add

# 现在 app 导入时，所有 logger.add() 调用都会被静默消化
from fastapi.testclient import TestClient
from src.main import app
from src.core.storage.database import db_manager

# 恢复 loguru 以便测试断言使用（但不再输出到控制台）
_raw_logger.add = _original_add

import pytest

ADMIN = {"username": "admin", "password": "123456"}


@pytest.fixture(scope="session")
def client():
    """创建 TestClient — session 级，整个测试运行只创建一次"""
    db_manager.create_tables()
    with TestClient(app) as c:
        yield c
    try:
        db_manager.drop_tables()
    except Exception:
        pass


@pytest.fixture(scope="session")
def auth(client):
    """获取认证 token — session 级，只登录一次"""
    captcha_resp = client.get("/api/auth/captcha")
    if captcha_resp.status_code != 200:
        pytest.skip("验证码接口不可用")
    cap = captcha_resp.json()

    resp = client.post("/api/auth/login", json={
        "username": ADMIN["username"],
        "password": ADMIN["password"],
        "captcha_uuid": cap["uuid"],
        "captcha_code": cap.get("code", ""),
    })
    if resp.status_code != 200:
        from src.auth.service import auth_service
        try:
            auth_service.create_user(ADMIN["username"], ADMIN["password"], "test@test.com")
        except Exception:
            pass
        from src.api.auth_api import create_jwt_token
        token = create_jwt_token(1, ADMIN["username"], "admin", True, True)
    else:
        data = resp.json()
        token = data.get("token", "")

    return {
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"} if token else {}
    }
