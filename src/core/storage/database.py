#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/database.py

"""
数据库管理器 - SQLAlchemy ORM

功能：
1. 支持 SQLite、MariaDB、PostgreSQL
2. 同步/异步双模式支持
3. 连接池管理
4. 表创建/删除

设计原则（核心）：
1. create_tables() 只创建表，不导入任何业务模块
2. 不依赖任何第三方数据源 SDK
3. 使用 SQLAlchemy 的 declarative_base
4. 异步模式使用 asyncmy / asyncpg / aiosqlite

注意：
- 此模块不导入 src.core.models（Pydantic 模型）
- ORM 模型在 src.core.storage.orm.models 中定义
- 业务模型在 src.core.models 中定义（Pydantic）
"""

from typing import AsyncGenerator, Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from src.config.settings import settings
from src.core.utils.logger import logger
from src.core.storage.orm.models import Base


class DatabaseManager:
    """数据库管理器（支持同步/异步）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        """初始化数据库管理器"""
        self.db_url = settings.DATABASE_URL
        self._engine = None
        self._async_engine = None
        self._session_factory = None
        self._async_session_factory = None
        self._setup()

    def _setup(self):
        """初始化数据库连接"""
        db_url = self.db_url

        # ===== SQLite =====
        if db_url.startswith("sqlite"):
            self._engine = create_engine(
                db_url,
                connect_args={"check_same_thread": False},
                echo=settings.DB_ECHO
            )
            self._async_engine = create_async_engine(
                db_url.replace("sqlite://", "sqlite+aiosqlite://"),
                echo=settings.DB_ECHO
            )

        # ===== MariaDB =====
        elif db_url.startswith("mariadb"):
            self._engine = create_engine(
                db_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
            async_url = db_url.replace("mariadb://", "mariadb+asyncmy://")
            self._async_engine = create_async_engine(
                async_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )

        # ===== PostgreSQL =====
        elif db_url.startswith("postgresql"):
            self._engine = create_engine(
                db_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
            async_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
            self._async_engine = create_async_engine(
                async_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )

        # ===== 其他（默认使用 SQLite） =====
        else:
            logger.warning(f"不支持的数据库类型: {db_url}，回退到 SQLite")
            self._engine = create_engine(
                "sqlite:///data/trading.db",
                connect_args={"check_same_thread": False},
                echo=settings.DB_ECHO
            )
            self._async_engine = create_async_engine(
                "sqlite+aiosqlite:///data/trading.db",
                echo=settings.DB_ECHO
            )

        self._session_factory = sessionmaker(bind=self._engine)
        self._async_session_factory = async_sessionmaker(
            bind=self._async_engine
        ) if self._async_engine else None

        logger.info(f"数据库连接成功: {db_url.split('://')[0]}://***")

    # ==================== Session 获取 ====================

    def get_session(self) -> Session:
        """获取同步 Session"""
        return self._session_factory()

    def get_async_session(self) -> AsyncSession:
        """获取异步 Session"""
        if not self._async_session_factory:
            raise RuntimeError("异步数据库连接未初始化")
        return self._async_session_factory()

    async def get_async_session_context(self) -> AsyncGenerator[AsyncSession, None]:
        """异步上下文管理器（用于 FastAPI 依赖注入）"""
        async with self.get_async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    @property
    def engine(self):
        return self._engine

    @property
    def async_engine(self):
        return self._async_engine

    # ==================== 表管理 ====================

    def create_tables(self):
        """
        创建所有数据库表

        注意：此方法不导入任何业务模块，仅使用 ORM 模型定义。
        可以安全地在 init_db.py 中调用。
        """
        Base.metadata.create_all(self._engine)
        logger.info("数据库表创建完成")

    def drop_tables(self):
        """删除所有数据库表（慎用）"""
        Base.metadata.drop_all(self._engine)
        logger.warning("数据库表已删除")

    # ==================== 便捷查询方法 ====================

    def save_account(self, account_data: dict):
        """保存资金账户"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            account = FundingAccountModel(**account_data)
            session.add(account)
            session.commit()

    def get_account(self, account_id: str):
        """获取资金账户"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            return session.query(FundingAccountModel).filter(
                FundingAccountModel.id == account_id
            ).first()

    def get_all_accounts(self, account_type: str = None):
        """获取所有资金账户"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            query = session.query(FundingAccountModel)
            if account_type:
                query = query.filter(FundingAccountModel.account_type == account_type)
            return query.all()

    def execute(self, sql: str, params: tuple = ()):
        """执行原生 SQL（用于简单操作）"""
        with self.get_session() as session:
            result = session.execute(sql, params)
            session.commit()
            return result


# 创建全局单例
db_manager = DatabaseManager()