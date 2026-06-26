#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/dependencies.py

"""
FastAPI 依赖注入函数

功能：
1. JWT Token 解析和用户认证
2. 可选用户认证（某些接口允许匿名）
3. 权限检查依赖

设计原则：
- 集中管理所有依赖注入函数
- 所有需要认证的 API 使用 get_current_user
- 可选认证的 API 使用 get_optional_user
"""

import os
from datetime import datetime
from typing import Optional

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

JWT_SECRET = os.getenv("JWT_SECRET", "your-jwt-secret-change-in-production")
JWT_ALGORITHM = "HS256"

security = HTTPBearer()
security_optional = HTTPBearer(auto_error=False)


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
        raise HTTPException(status_code=401, detail="Token已过期，请重新登录")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="无效的Token，请重新登录")


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    获取当前用户（必须认证）

    供需要用户登录的 API 路由使用。

    Args:
        credentials: Bearer Token

    Returns:
        用户信息字典 {user_id, username, is_staff, exp, iat}

    Raises:
        HTTPException: Token 无效、过期或格式错误
    """
    if credentials is None:
        raise HTTPException(status_code=401, detail="未提供认证Token")

    payload = decode_jwt_token(credentials.credentials)

    return {
        "user_id": payload.get("user_id"),
        "username": payload.get("username"),
        "is_staff": payload.get("is_staff", False),
        "exp": payload.get("exp"),
        "iat": payload.get("iat"),
    }


async def get_optional_user(credentials: HTTPAuthorizationCredentials = Depends(security_optional)) -> Optional[dict]:
    """
    获取当前用户（可选认证）

    供允许匿名访问但有用户时提供额外功能的 API 使用。

    Args:
        credentials: Bearer Token（可选）

    Returns:
        用户信息字典 或 None
    """
    if credentials is None:
        return None

    try:
        payload = decode_jwt_token(credentials.credentials)
        return {
            "user_id": payload.get("user_id"),
            "username": payload.get("username"),
            "is_staff": payload.get("is_staff", False),
        }
    except HTTPException:
        return None


async def require_staff_user(current_user: dict = Depends(get_current_user)) -> dict:
    """
    要求管理员用户

    仅允许 is_staff=True 的用户访问。

    Args:
        current_user: 当前用户信息

    Returns:
        用户信息字典

    Raises:
        HTTPException: 用户不是管理员
    """
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user