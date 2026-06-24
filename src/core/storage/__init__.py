#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/__init__.py

"""
持久化存储模块

功能：
1. 数据库连接管理（同步/异步）
2. ORM 数据模型定义（15+张表）
3. 数据仓库层（Repository）

设计原则：
- 使用 SQLAlchemy ORM
- 支持 SQLite、MariaDB、PostgreSQL
- 不依赖任何第三方数据源 SDK
- 数据库初始化（create_tables）不依赖业务模块
"""

from .database import DatabaseManager, db_manager
from .orm import (
    Base,
    OrderModel,
    TradeModel,
    PositionModel,
    DailyEquityModel,
    FundingAccountModel,
    ThirdPartyConfigModel,
    StrategyParamModel,
    OptimizationRunModel,
    StrategyInstanceModel,
    RiskRuleModel,
    BacktestTaskModel,
    UserStrategyModel,
    FactorDefinitionModel,
    NotificationModel,
    NotificationConfigModel,
    AuditLogModel,
)

__all__ = [
    'DatabaseManager',
    'db_manager',
    'Base',
    'OrderModel',
    'TradeModel',
    'PositionModel',
    'DailyEquityModel',
    'FundingAccountModel',
    'ThirdPartyConfigModel',
    'StrategyParamModel',
    'OptimizationRunModel',
    'StrategyInstanceModel',
    'RiskRuleModel',
    'BacktestTaskModel',
    'UserStrategyModel',
    'FactorDefinitionModel',
    'NotificationModel',
    'NotificationConfigModel',
    'AuditLogModel',
]