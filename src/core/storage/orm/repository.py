#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/orm/repository.py

"""
数据仓库层（Repository Pattern）

提供各数据表的 CRUD 操作封装，使用 SQLAlchemy ORM。

设计原则：
- 每个数据表对应一个 Repository
- 所有操作使用异步 Session
- 支持事务和批量操作

使用示例：
    async with db_manager.get_async_session() as session:
        repo = OrderRepository(session)
        order = await repo.get_by_id("ORD20260101001")
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import select, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.storage.orm.models import (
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


class OrderRepository:
    """订单数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, order_data: Dict[str, Any]) -> OrderModel:
        """保存订单"""
        order = OrderModel(**order_data)
        self.session.add(order)
        await self.session.flush()
        return order

    async def get_by_id(self, order_id: str) -> Optional[OrderModel]:
        """根据订单ID获取订单"""
        result = await self.session.execute(
            select(OrderModel).where(OrderModel.order_id == order_id)
        )
        return result.scalar_one_or_none()

    async def get_by_account(self, account_id: str, limit: int = 100) -> List[OrderModel]:
        """获取账户的所有订单"""
        result = await self.session.execute(
            select(OrderModel)
            .where(OrderModel.account_id == account_id)
            .order_by(desc(OrderModel.created_at))
            .limit(limit)
        )
        return result.scalars().all()

    async def update_status(self, order_id: str, status: str,
                           filled_quantity: float = 0, filled_price: float = 0) -> bool:
        """更新订单状态"""
        order = await self.get_by_id(order_id)
        if not order:
            return False
        order.status = status
        order.filled_quantity = filled_quantity
        order.filled_price = filled_price
        order.updated_at = datetime.now()
        await self.session.flush()
        return True


class TradeRepository:
    """交易记录数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, trade_data: Dict[str, Any]) -> TradeModel:
        """保存交易记录"""
        trade = TradeModel(**trade_data)
        self.session.add(trade)
        await self.session.flush()
        return trade

    async def get_by_symbol(self, symbol: str, limit: int = 100) -> List[TradeModel]:
        """获取品种的所有交易记录"""
        result = await self.session.execute(
            select(TradeModel)
            .where(TradeModel.symbol == symbol)
            .order_by(desc(TradeModel.timestamp))
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_date_range(self, start_date: str, end_date: str,
                                symbol: Optional[str] = None, limit: int = 100) -> List[TradeModel]:
        """按日期范围获取交易记录"""
        query = select(TradeModel).where(
            and_(
                TradeModel.timestamp >= start_date,
                TradeModel.timestamp <= end_date
            )
        )
        if symbol:
            query = query.where(TradeModel.symbol == symbol)
        query = query.order_by(desc(TradeModel.timestamp)).limit(limit)
        result = await self.session.execute(query)
        return result.scalars().all()


class PositionRepository:
    """持仓数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_snapshot(self, positions: Dict[str, Dict], timestamp: str = None) -> None:
        """保存持仓快照"""
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        for symbol, pos in positions.items():
            snapshot = PositionModel(
                timestamp=timestamp,
                symbol=symbol,
                qty=pos.get('qty', 0),
                avg_price=pos.get('avg_price', 0),
                current_price=pos.get('current_price', 0),
                unrealized_pnl=pos.get('unrealized_pnl', 0)
            )
            self.session.add(snapshot)
        await self.session.flush()

    async def get_latest(self) -> List[PositionModel]:
        """获取最新持仓快照"""
        subquery = select(PositionModel.timestamp).order_by(desc(PositionModel.timestamp)).limit(1)
        result = await self.session.execute(
            select(PositionModel).where(PositionModel.timestamp == subquery.scalar_subquery())
        )
        return result.scalars().all()


class DailyEquityRepository:
    """每日权益数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, equity_data: Dict[str, Any]) -> DailyEquityModel:
        """保存每日权益"""
        equity = DailyEquityModel(**equity_data)
        self.session.add(equity)
        await self.session.flush()
        return equity

    async def get_by_days(self, days: int = 30) -> List[DailyEquityModel]:
        """获取最近N天权益"""
        result = await self.session.execute(
            select(DailyEquityModel)
            .order_by(desc(DailyEquityModel.date))
            .limit(days)
        )
        return result.scalars().all()


class FundingAccountRepository:
    """资金账户数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, account_data: Dict[str, Any]) -> FundingAccountModel:
        """保存资金账户"""
        account = FundingAccountModel(**account_data)
        self.session.add(account)
        await self.session.flush()
        return account

    async def get_by_id(self, account_id: str) -> Optional[FundingAccountModel]:
        """根据ID获取账户"""
        result = await self.session.execute(
            select(FundingAccountModel).where(FundingAccountModel.id == account_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, account_type: str = None) -> List[FundingAccountModel]:
        """获取所有账户"""
        query = select(FundingAccountModel)
        if account_type:
            query = query.where(FundingAccountModel.account_type == account_type)
        result = await self.session.execute(query.order_by(desc(FundingAccountModel.created_at)))
        return result.scalars().all()


class StrategyInstanceRepository:
    """策略实例数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, instance_data: Dict[str, Any]) -> StrategyInstanceModel:
        """保存策略实例"""
        instance = StrategyInstanceModel(**instance_data)
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def get_by_user(self, user_id: str, limit: int = 100) -> List[StrategyInstanceModel]:
        """获取用户的所有策略实例"""
        result = await self.session.execute(
            select(StrategyInstanceModel)
            .where(StrategyInstanceModel.user_id == user_id)
            .order_by(desc(StrategyInstanceModel.created_at))
            .limit(limit)
        )
        return result.scalars().all()

    async def update_status(self, instance_id: int, status: str, version: int) -> bool:
        """更新实例状态（乐观锁）"""
        result = await self.session.execute(
            select(StrategyInstanceModel).where(
                and_(
                    StrategyInstanceModel.id == instance_id,
                    StrategyInstanceModel.version == version
                )
            )
        )
        instance = result.scalar_one_or_none()
        if not instance:
            return False
        instance.status = status
        instance.version = version + 1
        instance.updated_at = datetime.now()
        await self.session.flush()
        return True


class RiskRuleRepository:
    """风控规则数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, rule_data: Dict[str, Any]) -> RiskRuleModel:
        """保存风控规则"""
        rule = RiskRuleModel(**rule_data)
        self.session.add(rule)
        await self.session.flush()
        return rule

    async def get_by_user(self, user_id: str) -> List[RiskRuleModel]:
        """获取用户的所有风控规则"""
        result = await self.session.execute(
            select(RiskRuleModel)
            .where(RiskRuleModel.user_id == user_id)
            .order_by(desc(RiskRuleModel.priority))
        )
        return result.scalars().all()

    async def update_status(self, rule_id: int, is_active: bool, version: int) -> bool:
        """更新规则状态（乐观锁）"""
        result = await self.session.execute(
            select(RiskRuleModel).where(
                and_(
                    RiskRuleModel.id == rule_id,
                    RiskRuleModel.version == version
                )
            )
        )
        rule = result.scalar_one_or_none()
        if not rule:
            return False
        rule.is_active = is_active
        rule.version = version + 1
        rule.updated_at = datetime.now()
        await self.session.flush()
        return True