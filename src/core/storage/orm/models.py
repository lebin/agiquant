#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/orm/models.py

"""
ORM 数据表定义（SQLAlchemy）

所有数据库表模型集中定义在此文件中。
使用 SQLAlchemy 的 declarative_base。

设计原则：
- 不依赖任何第三方数据源 SDK
- 表结构与业务模型（Pydantic）分离
- 支持数据库迁移（Alembic）
"""

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, JSON,
    UniqueConstraint, Index
)
from sqlalchemy.orm import declarative_base
from datetime import datetime

# 创建 ORM 基类
Base = declarative_base()


class OrderModel(Base):
    """订单表"""
    __tablename__ = "orders"

    id = Column(String(64), primary_key=True)
    account_id = Column(String(64), nullable=False)
    account_type = Column(String(16), nullable=False)
    symbol = Column(String(32), nullable=False)
    side = Column(String(8), nullable=False)
    order_type = Column(String(16), nullable=False)
    quantity = Column(Float, nullable=False)
    price = Column(Float)
    stop_price = Column(Float)
    status = Column(String(16), nullable=False)
    filled_quantity = Column(Float, default=0)
    filled_price = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    order_ref = Column(String(64))
    strategy_id = Column(String(64))
    signal_type = Column(String(32))
    comment = Column(Text)

    __table_args__ = (
        Index("idx_orders_symbol", "symbol"),
        Index("idx_orders_status", "status"),
        Index("idx_orders_created_at", "created_at"),
    )


class TradeModel(Base):
    """交易记录表"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(32), nullable=False)
    side = Column(String(8), nullable=False)
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    commission = Column(Float, default=0)
    pnl = Column(Float, default=0)
    strategy_id = Column(String(64))
    signal_type = Column(String(32))
    order_ref = Column(String(64))

    __table_args__ = (
        Index("idx_trades_symbol", "symbol"),
        Index("idx_trades_timestamp", "timestamp"),
    )


class PositionModel(Base):
    """持仓快照表"""
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(32), nullable=False)
    qty = Column(Float, nullable=False)
    avg_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, nullable=False)

    __table_args__ = (
        Index("idx_positions_symbol", "symbol"),
        Index("idx_positions_timestamp", "timestamp"),
    )


class DailyEquityModel(Base):
    """每日权益表"""
    __tablename__ = "daily_equity"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(String(16), unique=True, nullable=False)
    total_equity = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    market_value = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, nullable=False)
    realized_pnl = Column(Float, nullable=False)
    daily_return = Column(Float, default=0)

    __table_args__ = (
        Index("idx_daily_equity_date", "date"),
    )


class FundingAccountModel(Base):
    """资金账户表（加密存储）"""
    __tablename__ = "funding_accounts"

    id = Column(String(64), primary_key=True)
    name = Column(String(64), nullable=False)
    account_type = Column(String(16), nullable=False)
    broker = Column(String(32), nullable=False)
    account_number = Column(String(32))
    encrypted_password = Column(Text)
    encrypted_trade_password = Column(Text)
    status = Column(String(16), default="active")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class ThirdPartyConfigModel(Base):
    """第三方服务配置表（加密存储）"""
    __tablename__ = "third_party_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_type = Column(String(32), nullable=False)
    config_name = Column(String(32), nullable=False)
    config_data = Column(Text, nullable=False)
    auth_type = Column(String(32), default="custom")
    is_default = Column(Integer, default=0)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("source_type", "config_name", name="uq_source_config"),
        Index("idx_third_party_config_source", "source_type"),
    )


class StrategyParamModel(Base):
    """策略参数表"""
    __tablename__ = "strategy_params"

    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_id = Column(String(64), nullable=False)
    param_name = Column(String(64), nullable=False)
    param_value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class OptimizationRunModel(Base):
    """优化运行记录表"""
    __tablename__ = "optimization_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), unique=True, nullable=False)
    symbol = Column(String(32), nullable=False)
    target_metric = Column(String(32), nullable=False)
    param_ranges = Column(Text, nullable=False)
    best_params = Column(Text, nullable=False)
    best_value = Column(Float, nullable=False)
    n_trials = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.now)