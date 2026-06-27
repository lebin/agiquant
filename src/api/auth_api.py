#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: auth_api.py
# 相对路径: src/api/auth_api.py
# 功能: 用户认证API，提供JWT登录/刷新/登出/用户信息/验证码接口
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
用户认证 API

功能：
1. 用户登录（JWT Token + 验证码）
2. Token 刷新
3. 用户登出
4. 获取当前用户信息
5. 获取验证码

认证方式：JWT Token
"""

import os
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

# ============================================================
# 配置
# ============================================================

JWT_SECRET = os.getenv("JWT_SECRET", "agiquant-jwt-secret-2026")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "30"))
JWT_ALGORITHM = "HS256"

# ============================================================
# 路由和 Security
# ============================================================

router = APIRouter(prefix="/auth", tags=["认证管理"])
security = HTTPBearer(auto_error=False)


# ============================================================
# 数据模型
# ============================================================

class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")
    captcha_uuid: str = Field(..., description="验证码UUID")
    captcha_code: str = Field(..., description="验证码")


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


class UserInfoResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    email: Optional[str]
    role: str
    is_staff: bool
    is_superuser: bool


class CaptchaResponse(BaseModel):
    """验证码响应"""
    uuid: str = Field(..., description="验证码UUID")
    image: str = Field(..., description="验证码SVG图片")


# ============================================================
# JWT 辅助函数
# ============================================================

def create_jwt_token(user_id: int, username: str, role: str = "viewer",
                    is_staff: bool = False, is_superuser: bool = False) -> str:
    """生成 JWT Token"""
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "is_staff": is_staff,
        "is_superuser": is_superuser,
        "exp": datetime.utcnow() + timedelta(days=JWT_EXPIRE_DAYS),
        "iat": datetime.utcnow(),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    # PyJWT 2.x 返回 bytes，需要解码为字符串
    if isinstance(token, bytes):
        token = token.decode('utf-8')
    return token


def decode_jwt_token(token: str) -> dict:
    """解码 JWT Token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="无效Token")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """获取当前用户（依赖注入）"""
    if credentials is None:
        raise HTTPException(status_code=401, detail="未提供认证凭据")
    
    payload = decode_jwt_token(credentials.credentials)
    return {
        "user_id": payload["user_id"],
        "username": payload["username"],
        "role": payload.get("role", "viewer"),
        "is_staff": payload.get("is_staff", False),
        "is_superuser": payload.get("is_superuser", False),
    }


def require_permission(permission: str):
    """权限检查依赖"""
    async def check(current_user: dict = Depends(get_current_user)) -> dict:
        from src.auth.models import Role
        if current_user.get("is_superuser"):
            return current_user
        role = current_user.get("role", "viewer")
        perms = Role.PERMISSIONS.get(role, [])
        if "*" not in perms and permission not in perms:
            raise HTTPException(status_code=403, detail=f"无权限: {permission}")
        return current_user
    return check


# ============================================================
# API 接口
# ============================================================

@router.get("/captcha", response_model=CaptchaResponse, summary="获取验证码")
async def get_captcha():
    """
    获取图形验证码

    返回：
    - uuid: 验证码UUID（用于后续验证）
    - image: SVG格式的验证码图片
    """
    from src.auth.captcha import captcha_generator
    uuid, svg = captcha_generator.generate()
    return CaptchaResponse(uuid=uuid, image=svg)


@router.post("/login", response_model=LoginResponse, summary="用户登录")
async def login(request: LoginRequest):
    """
    用户登录，获取 JWT Token

    需要提供验证码进行验证。
    """
    from src.auth.service import auth_service
    from src.auth.captcha import captcha_generator

    # 验证验证码
    if not captcha_generator.verify(request.captcha_uuid, request.captcha_code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")

    # 验证用户名密码
    user = auth_service.authenticate(request.username, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="账户已被禁用")

    token = create_jwt_token(user.id, user.username, user.role, user.is_staff, user.is_superuser)

    return LoginResponse(
        token=token,
        user_id=user.id,
        username=user.username,
        is_staff=user.is_staff,
        expires_in=JWT_EXPIRE_DAYS * 86400,
    )


@router.post("/refresh", response_model=RefreshResponse, summary="刷新Token")
async def refresh_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """刷新 JWT Token"""
    if credentials is None:
        raise HTTPException(status_code=401, detail="未提供认证凭据")
    
    payload = decode_jwt_token(credentials.credentials)
    new_token = create_jwt_token(
        user_id=payload["user_id"],
        username=payload["username"],
        role=payload.get("role", "viewer"),
        is_staff=payload.get("is_staff", False),
        is_superuser=payload.get("is_superuser", False),
    )

    return RefreshResponse(
        token=new_token,
        expires_in=JWT_EXPIRE_DAYS * 86400,
    )


@router.post("/logout", summary="用户登出")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """用户登出（客户端删除Token即可）"""
    return {"message": "登出成功"}


@router.get("/me", response_model=UserInfoResponse, summary="获取当前用户信息")
async def get_me(current_user: dict = Depends(get_current_user)):
    """获取当前登录用户的信息"""
    from src.auth.service import auth_service

    user = auth_service.get_user(current_user["user_id"])
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    return UserInfoResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_staff=user.is_staff,
        is_superuser=user.is_superuser,
    )


async def get_current_active_user(current_user: dict = Depends(get_current_user)) -> dict:
    """获取当前活跃用户（兼容旧接口）"""
    return current_user


@router.get("/users", summary="获取用户列表")
async def list_users(
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """获取用户列表（需要管理员权限）"""
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="无权限")

    from src.auth.service import auth_service
    items, total = auth_service.list_users(page, page_size)
    return {"items": items, "total": total}


@router.post("/users", summary="创建用户")
async def create_user(
    username: str,
    password: str,
    email: str = "",
    current_user: dict = Depends(get_current_user)
):
    """创建用户（需要管理员权限）"""
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="无权限")

    from src.auth.service import auth_service

    existing = auth_service.get_user_by_username(username)
    if existing:
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = auth_service.create_user(username, password, email)
    return {"message": "用户创建成功", "user": user.to_dict()}
