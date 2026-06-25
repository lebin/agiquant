#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/session.py

"""
数据库会话管理

提供数据库会话的依赖注入，用于 FastAPI 路由。
"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.storage.database import db_manager


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库会话（FastAPI 依赖注入）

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