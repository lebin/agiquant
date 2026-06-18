#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/dependencies.py

from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.storage.database import db_manager


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库 Session（FastAPI 依赖注入）"""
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
    """获取当前用户（JWT 验证，待实现）"""
    # 简化实现，实际需验证 JWT Token
    return {"id": "user_001", "name": "admin"}