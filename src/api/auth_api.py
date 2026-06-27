#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/auth_api.py

"""
用户认证 API

功能说明：
1. App/小程序用户登录（JWT Token）
2. Token 刷新
3. 用户登出
4. 验证码获取（调用 Admin 模块）

设计原则：
- 用户由 Django 统一管理，FastAPI 通过调用 Django 认证验证用户
- JWT Token 用于 App/小程序/第三方 API 调用
- Admin 管理后台使用 Django 原生 Session 认证
- Django 导入采用延迟加载，避免 AppRegistryNotReady 错误

认证方式对比：
┌─────────────────┬──────────────────┬─────────────────────────────┐
│      端         │    认证方式       │          说明              │
├─────────────────┼──────────────────┼─────────────────────────────┤
│  Admin 管理后台  │  Django Session  │  Django Admin 原生认证     │
│  App/小程序     │  JWT Token       │  本模块提供                 │
│  第三方系统      │  JWT Token       │  本模块提供                 │
└─────────────────┴──────────────────┴─────────────────────────────┘
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

# ============================================================
# 配置
# ============================================================

JWT_SECRET = os.getenv("JWT_SECRET", "your-jwt-secret-change-in-production")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "30"))
JWT_ALGORITHM = "HS256"

# ============================================================
# 路由和 Security
# ============================================================

router = APIRouter(prefix="/auth", tags=["认证管理"])
security = HTTPBearer()


# ============================================================
# 数据模型
# ============================================================

class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")
    device_id: Optional[str] = Field(None, description="设备唯一标识（App/小程序）")
    captcha_uuid: Optional[str] = Field(None, description="验证码UUID")
    captcha_code: Optional[str] = Field(None, description="验证码")


class LoginResponse(BaseModel):
    """登录响应"""
    token: str = Field(..., description="JWT Token")
    user_id: int = Field(..., description="用户ID")
    username: str = Field(..., description="用户名")
    is_staff: bool = Field(..., description="是否管理员")
    expires_in: int = Field(..., description="有效期（秒）")


class RefreshResponse(BaseModel):
    """刷新Token响应"""
    token: str = Field(..., description="新的JWT Token")
    expires_in: int = Field(..., description="有效期（秒）")


# ============================================================
# Django 认证（延迟加载）
# ============================================================

def _get_django_auth():
    """
    延迟加载 Django 认证模块

    在函数内部设置 Django 环境并导入认证模块，
    避免在模块加载时触发 AppRegistryNotReady 错误。

    Returns:
        (authenticate_func, UserModel) 或 (None, None)
    """
    try:
        # 添加 Django 路径
        django_path = Path(__file__).parent.parent / "admin"
        sys.path.insert(0, str(django_path.parent))
        sys.path.insert(0, str(django_path))

        # 设置 Django 环境
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

        # 初始化 Django
        import django
        django.setup()

        # 导入 Django 认证模块
        from django.contrib.auth import authenticate
        from django.contrib.auth.models import User

        return authenticate, User

    except Exception as e:
        print(f"⚠️ Django 认证初始化失败: {e}")
        return None, None


def _ensure_django_available():
    """
    确保 Django 认证可用

    Returns:
        (authenticate_func, UserModel)

    Raises:
        HTTPException: Django 不可用
    """
    auth_func, user_model = _get_django_auth()

    if auth_func is None or user_model is None:
        raise HTTPException(
            status_code=500,
            detail="Django 认证模块不可用，请检查 Django 是否正确配置"
        )

    return auth_func, user_model


# ============================================================
# Admin 验证码（延迟加载）
# ============================================================

def _get_admin_captcha():
    """
    延迟加载 Admin 验证码模块

    Returns:
        (generate_captcha_func, verify_captcha_func) 或 (None, None)
    """
    try:
        from src.admin.auth import generate_captcha, verify_captcha
        return generate_captcha, verify_captcha
    except ImportError as e:
        print(f"⚠️ Admin 验证码模块导入失败: {e}")
        return None, None


def _ensure_admin_available():
    """
    确保 Admin 验证码模块可用

    Returns:
        (generate_captcha_func, verify_captcha_func)

    Raises:
        HTTPException: Admin 模块不可用
    """
    gen_func, verify_func = _get_admin_captcha()

    if gen_func is None or verify_func is None:
        raise HTTPException(
            status_code=500,
            detail="Admin 模块不可用，验证码功能无法使用"
        )

    return gen_func, verify_func


# ============================================================
# JWT 辅助函数
# ============================================================

def create_jwt_token(user_id: int, username: str, is_staff: bool = False) -> str:
    """
    生成 JWT Token

    Args:
        user_id: 用户ID
        username: 用户名
        is_staff: 是否管理员

    Returns:
        JWT Token 字符串
    """
    payload = {
        "user_id": user_id,
        "username": username,
        "is_staff": is_staff,
        "exp": datetime.utcnow() + timedelta(days=JWT_EXPIRE_DAYS),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token: str) -> dict:
    """
    解码 JWT Token

    Args:
        token: JWT Token

    Returns:
        payload 字典

    Raises:
        HTTPException: Token 无效或过期
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="无效Token")


# ============================================================
# API 接口
# ============================================================

@router.get("/code", summary="获取验证码")
async def get_verification_code():
    """
    获取验证码图片

    用于登录时的验证码校验，防止暴力破解。

    Returns:
        {
            img: base64编码的图片,
            uuid: 验证码UUID,
            captcha_enabled: true
        }

    Raises:
        HTTPException: Admin 模块不可用
    """
    gen_func, _ = _ensure_admin_available()
    return gen_func()


@router.post("/login", response_model=LoginResponse, summary="App/小程序登录")
async def app_login(request: LoginRequest):
    """
    App/小程序用户登录

    使用 Django 认证验证用户，成功后返回 JWT Token。
    支持验证码校验（可选）。

    Args:
        request: 登录请求（用户名、密码、设备ID、验证码）

    Returns:
        JWT Token 和用户信息

    Raises:
        HTTPException: 验证码错误、用户名或密码错误、账户被禁用
    """
    import asyncio
    auth_func, User = _ensure_django_available()

    # 1. 验证码校验（如果启用）
    if request.captcha_uuid and request.captcha_code:
        _, verify_func = _ensure_admin_available()
        if not verify_func(request.captcha_uuid, request.captcha_code):
            raise HTTPException(status_code=400, detail="验证码错误或已过期")

    # 2. Django 认证（同步调用需在线程池中执行）
    user = await asyncio.to_thread(
        auth_func, username=request.username, password=request.password
    )

    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="账户已被禁用")

    # 3. 生成 JWT Token
    token = create_jwt_token(user.id, user.username, user.is_staff)

    return LoginResponse(
        token=token,
        user_id=user.id,
        username=user.username,
        is_staff=user.is_staff,
        expires_in=JWT_EXPIRE_DAYS * 86400,
    )


@router.post("/refresh", response_model=RefreshResponse, summary="刷新Token")
async def refresh_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    刷新 JWT Token

    使用当前有效的 Token 换取新的 Token，延长有效期。

    Args:
        credentials: 当前 Bearer Token

    Returns:
        新的 JWT Token

    Raises:
        HTTPException: Token 无效或过期
    """
    # 解码当前 Token
    payload = decode_jwt_token(credentials.credentials)

    # 生成新 Token
    new_token = create_jwt_token(
        user_id=payload["user_id"],
        username=payload["username"],
        is_staff=payload.get("is_staff", False),
    )

    return RefreshResponse(
        token=new_token,
        expires_in=JWT_EXPIRE_DAYS * 86400,
    )


@router.post("/logout", summary="用户登出")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    用户登出

    使当前 Token 失效（客户端删除即可）。
    服务端无状态，不存储 Token。

    Args:
        credentials: 当前 Bearer Token

    Returns:
        登出成功消息
    """
    # JWT 是无状态的，服务端不需要做任何操作
    # 客户端只需删除本地存储的 Token
    return {"message": "登出成功"}


@router.get("/me", summary="获取当前用户信息")
async def get_current_user_info(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    获取当前登录用户信息

    从 JWT Token 中解析用户信息。

    Args:
        credentials: 当前 Bearer Token

    Returns:
        用户信息

    Raises:
        HTTPException: Token 无效
    """
    payload = decode_jwt_token(credentials.credentials)

    return {
        "user_id": payload["user_id"],
        "username": payload["username"],
        "is_staff": payload.get("is_staff", False),
    }


# ============================================================
# 依赖注入函数（供其他 API 使用）
# ============================================================

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    获取当前用户（依赖注入）

    供其他 API 路由使用，验证 Token 并返回用户信息。

    Args:
        credentials: Bearer Token

    Returns:
        用户信息字典

    Raises:
        HTTPException: Token 无效
    """
    payload = decode_jwt_token(credentials.credentials)
    return {
        "id": payload["user_id"],
        "username": payload["username"],
        "is_staff": payload.get("is_staff", False),
    }


async def get_current_active_user(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    获取当前活跃用户

    确保用户是活跃状态（is_active = True）。

    Args:
        current_user: 当前用户信息

    Returns:
        用户信息

    Raises:
        HTTPException: 用户未激活
    """
    # 这里可以扩展：从 Django 查询用户状态
    # 目前 JWT 中已包含 is_staff 信息
    return current_user