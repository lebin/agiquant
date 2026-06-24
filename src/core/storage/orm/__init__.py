#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/orm/__init__.py

"""
ORM 模型模块

定义所有数据库表模型（SQLAlchemy ORM）：
1. OrderModel: 订单表
2. TradeModel: 交易记录表
3. PositionModel: 持仓快照表
4. DailyEquityModel: 每日权益表
5. FundingAccountModel: 资金账户表
6. ThirdPartyConfigModel: 第三方服务配置表
7. StrategyParamModel: 策略参数表
8. OptimizationRunModel: 优化运行记录表
9. StrategyInstanceModel: 策略实例表
10. RiskRuleModel: 风控规则表
11. BacktestTaskModel: 回测任务表
12. UserStrategyModel: 用户自定义策略表
13. FactorDefinitionModel: 因子定义表
14. NotificationModel: 通知消息表
15. NotificationConfigModel: 通知配置表
16. AuditLogModel: 审计日志表

设计原则：
- 使用 SQLAlchemy 的 declarative_base
- 不依赖任何第三方数据源 SDK
- 所有表定义在 models.py 中集中管理
"""

from .models import (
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