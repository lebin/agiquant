#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/dependencies.py

"""
FastAPI 依赖注入

功能：
1. 数据库会话管理
2. 用户认证（JWT）

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用异步数据库会话
"""

from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.storage.database import db_manager
from src.core.utils.logger import logger


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库 Session（FastAPI 依赖注入）

    使用异步上下文管理器，自动处理提交和回滚。

    Yields:
        AsyncSession: 数据库会话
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


async def get_current_user(token: Optional[str] = None):
    """
    获取当前用户（JWT 验证，待实现）

    当前为简化实现，直接返回模拟用户。
    生产环境需要实现 JWT Token 验证逻辑。

    Args:
        token: JWT Token

    Returns:
        用户信息字典
    """
    # TODO: 实现 JWT Token 验证
    return {"id": "user_001", "name": "admin"}