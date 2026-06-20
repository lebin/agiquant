#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/database.py

"""
数据库管理器 - SQLAlchemy ORM
支持 SQLite、MariaDB、PostgreSQL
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
        self.db_url = settings.DATABASE_URL
        self._engine = None
        self._async_engine = None
        self._session_factory = None
        self._async_session_factory = None
        self._setup()

    def _setup(self):
        """初始化数据库连接"""
        if self.db_url.startswith("sqlite"):
            self._engine = create_engine(
                self.db_url,
                connect_args={"check_same_thread": False},
                echo=settings.DB_ECHO
            )
            self._async_engine = create_async_engine(
                self.db_url.replace("sqlite://", "sqlite+aiosqlite://"),
                echo=settings.DB_ECHO
            )
        elif self.db_url.startswith("mariadb"):
            self._engine = create_engine(
                self.db_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
            async_url = self.db_url.replace("mariadb://", "mariadb+asyncmy://")
            self._async_engine = create_async_engine(
                async_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
        elif self.db_url.startswith("postgresql"):
            self._engine = create_engine(
                self.db_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
            async_url = self.db_url.replace("postgresql://", "postgresql+asyncpg://")
            self._async_engine = create_async_engine(
                async_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
        else:
            self._engine = create_engine(self.db_url, echo=settings.DB_ECHO)
            self._async_engine = None

        self._session_factory = sessionmaker(bind=self._engine)
        self._async_session_factory = async_sessionmaker(bind=self._async_engine) if self._async_engine else None

        logger.info(f"数据库连接成功: {self.db_url}")

    def get_session(self) -> Session:
        """获取同步 Session"""
        return self._session_factory()

    def get_async_session(self) -> AsyncSession:
        """获取异步 Session"""
        if not self._async_session_factory:
            raise RuntimeError("异步数据库连接未初始化")
        return self._async_session_factory()

    @property
    def engine(self):
        return self._engine

    @property
    def async_engine(self):
        return self._async_engine

    def create_tables(self):
        """创建所有表（纯净操作，不依赖业务模块）"""
        Base.metadata.create_all(self._engine)
        logger.info("数据库表创建完成")

    def drop_tables(self):
        """删除所有表（慎用）"""
        Base.metadata.drop_all(self._engine)
        logger.warning("数据库表已删除")

    # ==================== 以下为便捷查询方法（直接使用 SQLAlchemy） ====================

    def save_order(self, order_data: dict):
        """保存订单"""
        from src.core.storage.orm.models import OrderModel
        with self.get_session() as session:
            order = OrderModel(**order_data)
            session.add(order)
            session.commit()

    def get_order(self, order_id: str):
        """获取订单"""
        from src.core.storage.orm.models import OrderModel
        with self.get_session() as session:
            return session.query(OrderModel).filter(OrderModel.id == order_id).first()

    def get_trades(self, symbol: str = None, start_date: str = None,
                   end_date: str = None, limit: int = 100):
        """获取交易记录"""
        from src.core.storage.orm.models import TradeModel
        with self.get_session() as session:
            query = session.query(TradeModel)
            if symbol:
                query = query.filter(TradeModel.symbol == symbol)
            if start_date:
                query = query.filter(TradeModel.timestamp >= start_date)
            if end_date:
                query = query.filter(TradeModel.timestamp <= end_date)
            return query.order_by(TradeModel.timestamp.desc()).limit(limit).all()

    # ... 其他便捷方法类似


# 创建全局单例
db_manager = DatabaseManager()