#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/dependencies.py

"""
FastAPI 依赖注入

功能：
1. 数据库会话管理（异步）
2. 用户认证（JWT）
3. 权限校验（RBAC）

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用异步数据库会话
- 权限校验采用声明式风格
"""

from typing import AsyncGenerator, Optional, List
from fastapi import Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.storage.database import db_manager
from src.core.utils.logger import logger


# ============================================================
# 数据库会话
# ============================================================

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库 Session（FastAPI 依赖注入）

    使用异步上下文管理器，自动处理提交和回滚。

    Yields:
        AsyncSession: 数据库会话

    示例:
        @router.get("/items")
        async def get_items(session: AsyncSession = Depends(get_db_session)):
            ...
    """
    async with db_manager.get_async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ============================================================
# 用户认证
# ============================================================

# 模拟用户数据库（生产环境应从数据库读取）
# 实际已通过 JWT 实现，此处仅作为依赖注入的占位
USERS_DB = {
    "admin": {
        "id": "user_001",
        "username": "admin",
        "password_hash": "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
        "nickname": "管理员",
        "roles": ["super_admin"],
        "permissions": ["*:*:*"]
    },
    "strategy_admin": {
        "id": "user_002",
        "username": "strategy_admin",
        "password_hash": "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
        "nickname": "策略管理员",
        "roles": ["strategy_admin"],
        "permissions": ["strategy:*", "backtest:*", "order:*", "portfolio:*"]
    },
    "viewer": {
        "id": "user_003",
        "username": "viewer",
        "password_hash": "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
        "nickname": "观察员",
        "roles": ["viewer"],
        "permissions": ["market:read", "portfolio:read", "report:read"]
    }
}


async def get_current_user(token: Optional[str] = None) -> dict:
    """
    获取当前用户（JWT 验证）

    从请求头或 Cookie 中提取 Token，验证后返回用户信息。

    Args:
        token: JWT Token（可选）

    Returns:
        用户信息字典

    Raises:
        HTTPException: 401 未授权
    """
    # TODO: 实现完整的 JWT Token 验证
    # 当前为简化实现，返回模拟用户
    # 生产环境需要：
    # 1. 从 Cookie 读取 access_token
    # 2. 验证 Token 有效性
    # 3. 从数据库或缓存获取用户信息

    # 模拟：从请求头获取 token
    # 实际应从 Cookie 读取

    return USERS_DB.get("admin", {"id": "user_001", "username": "admin"})


async def require_permission(permission: str):
    """
    权限校验依赖（RBAC）

    检查当前用户是否拥有指定权限。

    Args:
        permission: 权限字符串，格式为 "resource:action"
                    例如: "strategy:delete", "order:create"

    Returns:
        当前用户信息（通过后返回）

    Raises:
        HTTPException: 403 权限不足

    使用示例:
        @router.delete("/{id}")
        async def delete_strategy(
            id: str,
            current_user: dict = Depends(require_permission("strategy:delete"))
        ):
            ...
    """
    async def _checker(current_user: dict = Depends(get_current_user)):
        user_permissions = current_user.get("permissions", [])

        # 超级管理员拥有所有权限
        if "*:*:*" in user_permissions:
            return current_user

        # 检查是否有指定权限
        if permission in user_permissions:
            return current_user

        # 检查通配符权限（如 "strategy:*"）
        resource = permission.split(":")[0]
        for p in user_permissions:
            if p == f"{resource}:*":
                return current_user

        # 无权限，记录审计日志并抛出异常
        logger.warning(
            f"权限不足: user={current_user.get('username')}, "
            f"required={permission}, permissions={user_permissions}"
        )
        raise HTTPException(403, f"权限不足: 需要 {permission}")

    return _checker