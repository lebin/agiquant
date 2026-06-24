#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/auth_api.py

"""
用户认证 API

功能：
1. 用户登录（JWT Token）
2. 用户登出
3. 获取用户信息
4. 刷新 Token
5. 修改密码
6. 获取验证码

设计原则：
- Token 存储在 HttpOnly Cookie 中（防 XSS）
- 支持 Refresh Token 轮换
- 密码使用 SHA256 加密存储（生产环境使用 bcrypt）
"""

from fastapi import APIRouter, HTTPException, Response, Request
from pydantic import BaseModel
from typing import Optional
import time
import hashlib
import secrets
from src.core.utils.logger import logger
from src.api.dependencies import USERS_DB

router = APIRouter(prefix="/auth", tags=["认证管理"])

# ============================================================
# 数据模型
# ============================================================

class LoginRequest(BaseModel):
    """登录请求"""
    username: str
    password: str
    code: Optional[str] = None      # 验证码（可选）
    uuid: Optional[str] = None      # 验证码 UUID（可选）


class LoginResponse(BaseModel):
    """登录响应（不含 Token，Token 存储在 Cookie 中）"""
    user_info: dict
    message: str = "登录成功"


class PasswordChangeRequest(BaseModel):
    """修改密码请求"""
    old_password: str
    new_password: str


# ============================================================
# Token 存储（生产环境使用 Redis）
# ============================================================

# Token 存储格式: {token: {username, expires_at, refresh_token}}
TOKEN_STORE = {}


def hash_password(password: str) -> str:
    """密码哈希（SHA256）"""
    return hashlib.sha256(password.encode()).hexdigest()


def generate_token() -> str:
    """生成安全的随机 Token"""
    return secrets.token_urlsafe(32)


def generate_refresh_token() -> str:
    """生成 Refresh Token"""
    return secrets.token_urlsafe(64)


# ============================================================
# API 接口
# ============================================================

@router.post("/login", summary="用户登录")
async def login(request: LoginRequest, response: Response):
    """
    用户登录接口

    Args:
        request: 登录请求（用户名 + 密码）
        response: FastAPI Response（用于设置 Cookie）

    Returns:
        登录响应（用户信息）

    Raises:
        HTTPException: 401 用户名或密码错误
    """
    # 1. 验证用户名
    if request.username not in USERS_DB:
        logger.warning(f"登录失败: 用户不存在 {request.username}")
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    user = USERS_DB[request.username]

    # 2. 验证密码
    password_hash = hash_password(request.password)
    if password_hash != user["password_hash"]:
        logger.warning(f"登录失败: 密码错误 {request.username}")
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 3. 生成 Token
    token = generate_token()
    refresh_token = generate_refresh_token()

    # 4. 存储 Token（24小时过期）
    TOKEN_STORE[token] = {
        "username": request.username,
        "refresh_token": refresh_token,
        "expires_at": time.time() + 86400  # 24小时
    }

    # 5. 设置 HttpOnly Cookie（安全存储）
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,          # 禁止 JS 读取（防 XSS）
        secure=True,            # 仅 HTTPS 传输
        samesite="lax",         # 防 CSRF
        max_age=86400,          # 24小时过期
        path="/"
    )

    # Refresh Token 有效期更长（7天）
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=604800,         # 7天
        path="/"
    )

    # 返回用户信息（不包含密码）
    user_info = {
        "id": user.get("id", request.username),
        "username": user["username"],
        "nickname": user.get("nickname", user["username"]),
        "roles": user.get("roles", []),
        "permissions": user.get("permissions", [])
    }

    logger.info(f"用户登录成功: {request.username}")
    return LoginResponse(user_info=user_info)


@router.post("/logout", summary="用户登出")
async def logout(request: Request, response: Response):
    """
    用户登出，清除 Token

    Args:
        request: FastAPI Request
        response: FastAPI Response

    Returns:
        登出结果
    """
    # 从 Cookie 获取 Token
    token = request.cookies.get("access_token")
    if token and token in TOKEN_STORE:
        del TOKEN_STORE[token]

    # 清除 Cookie
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")

    logger.info("用户登出成功")
    return {"message": "登出成功"}


@router.get("/info", summary="获取用户信息")
async def get_user_info(request: Request):
    """
    获取当前登录用户信息

    Args:
        request: FastAPI Request（从 Cookie 读取 Token）

    Returns:
        用户信息

    Raises:
        HTTPException: 401 Token 无效或已过期
    """
    # 从 Cookie 获取 Token
    token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=401, detail="未登录")

    # 验证 Token
    if token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")

    token_data = TOKEN_STORE[token]

    # 检查是否过期
    if time.time() > token_data["expires_at"]:
        del TOKEN_STORE[token]
        raise HTTPException(status_code=401, detail="Token 已过期")

    username = token_data["username"]
    if username not in USERS_DB:
        raise HTTPException(status_code=404, detail="用户不存在")

    user = USERS_DB[username]

    return {
        "id": user.get("id", username),
        "username": user["username"],
        "nickname": user.get("nickname", user["username"]),
        "roles": user.get("roles", []),
        "permissions": user.get("permissions", [])
    }


@router.post("/refresh", summary="刷新 Token")
async def refresh_token(request: Request, response: Response):
    """
    刷新 Token 有效期

    使用 Refresh Token 换取新的 Access Token

    Args:
        request: FastAPI Request
        response: FastAPI Response

    Returns:
        新的 Access Token（存储在 Cookie 中）

    Raises:
        HTTPException: 401 Refresh Token 无效
    """
    # 从 Cookie 获取 Refresh Token
    refresh_token = request.cookies.get("refresh_token")

    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh Token 不存在")

    # 查找对应的 Access Token
    old_token = None
    for token, data in TOKEN_STORE.items():
        if data.get("refresh_token") == refresh_token:
            old_token = token
            break

    if not old_token:
        raise HTTPException(status_code=401, detail="Refresh Token 无效")

    token_data = TOKEN_STORE[old_token]

    # 生成新 Token
    new_token = generate_token()
    new_refresh_token = generate_refresh_token()

    # 更新存储
    TOKEN_STORE[new_token] = {
        "username": token_data["username"],
        "refresh_token": new_refresh_token,
        "expires_at": time.time() + 86400  # 重新设置24小时
    }

    # 删除旧 Token
    del TOKEN_STORE[old_token]

    # 更新 Cookie
    response.set_cookie(
        key="access_token",
        value=new_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=86400,
        path="/"
    )
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=604800,
        path="/"
    )

    logger.info("Token 刷新成功")
    return {"message": "Token 刷新成功"}


@router.put("/password", summary="修改密码")
async def change_password(
    request: Request,
    data: PasswordChangeRequest
):
    """
    修改用户密码

    Args:
        request: FastAPI Request
        data: 旧密码 + 新密码

    Returns:
        修改结果

    Raises:
        HTTPException: 401 Token 无效 / 400 旧密码错误
    """
    # 从 Cookie 获取 Token
    token = request.cookies.get("access_token")

    if not token or token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="未登录")

    token_data = TOKEN_STORE[token]
    username = token_data["username"]

    if username not in USERS_DB:
        raise HTTPException(status_code=404, detail="用户不存在")

    user = USERS_DB[username]

    # 验证旧密码
    old_password_hash = hash_password(data.old_password)
    if old_password_hash != user["password_hash"]:
        raise HTTPException(status_code=400, detail="旧密码错误")

    # 更新密码
    user["password_hash"] = hash_password(data.new_password)

    logger.info(f"用户密码已修改: {username}")
    return {"message": "密码修改成功"}


@router.get("/code", summary="获取验证码")
async def get_verification_code():
    """
    获取验证码图片（简化版本）

    Returns:
        验证码 UUID 和图片 Base64（实际生产环境应生成图片）
    """
    # 生成随机验证码
    import random
    import string

    code = ''.join(random.choices(string.digits, k=4))
    uuid = secrets.token_hex(16)

    # TODO: 生成真实的验证码图片
    # 简化版本：返回空图片，实际使用时可以禁用验证码

    return {
        "img": "",  # base64 编码的图片
        "uuid": uuid,
        "captcha_enabled": False  # 标记验证码已禁用
    }