#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/orm/repository.py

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
    AccountSnapshotModel,
    StrategyPositionModel,
    OptimizationTrialModel,
)


class OrderRepository:
    """订单数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, order_data: Dict[str, Any]) -> OrderModel:
        order = OrderModel(**order_data)
        self.session.add(order)
        await self.session.flush()
        return order

    async def get_by_id(self, order_id: str) -> Optional[OrderModel]:
        result = await self.session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        return result.scalar_one_or_none()

    async def get_by_account(self, account_id: str, limit: int = 100) -> List[OrderModel]:
        result = await self.session.execute(
            select(OrderModel)
            .where(OrderModel.account_id == account_id)
            .order_by(desc(OrderModel.created_at))
            .limit(limit)
        )
        return result.scalars().all()

    async def update_status(self, order_id: str, status: str,
                           filled_quantity: float = 0, filled_price: float = 0) -> bool:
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
        trade = TradeModel(**trade_data)
        self.session.add(trade)
        await self.session.flush()
        return trade

    async def get_by_symbol(self, symbol: str, limit: int = 100) -> List[TradeModel]:
        result = await self.session.execute(
            select(TradeModel)
            .where(TradeModel.symbol == symbol)
            .order_by(desc(TradeModel.timestamp))
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_date_range(self, start_date: str, end_date: str,
                                symbol: Optional[str] = None, limit: int = 100) -> List[TradeModel]:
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
        equity = DailyEquityModel(**equity_data)
        self.session.add(equity)
        await self.session.flush()
        return equity

    async def get_by_days(self, days: int = 30) -> List[DailyEquityModel]:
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
        account = FundingAccountModel(**account_data)
        self.session.add(account)
        await self.session.flush()
        return account

    async def get_by_id(self, account_id: str) -> Optional[FundingAccountModel]:
        result = await self.session.execute(
            select(FundingAccountModel).where(FundingAccountModel.id == account_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, account_type: str = None) -> List[FundingAccountModel]:
        query = select(FundingAccountModel)
        if account_type:
            query = query.where(FundingAccountModel.account_type == account_type)
        result = await self.session.execute(query.order_by(desc(FundingAccountModel.created_at)))
        return result.scalars().all()

    async def update_status(self, account_id: str, status: str) -> bool:
        account = await self.get_by_id(account_id)
        if not account:
            return False
        account.status = status
        account.updated_at = datetime.now()
        await self.session.flush()
        return True


class ThirdPartyConfigRepository:
    """第三方配置数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, source_type: str, config_name: str,
                   config_data: str, auth_type: str = "custom",
                   is_default: int = 0) -> ThirdPartyConfigModel:
        config = ThirdPartyConfigModel(
            source_type=source_type,
            config_name=config_name,
            config_data=config_data,
            auth_type=auth_type,
            is_default=is_default,
            is_active=1
        )
        self.session.add(config)
        await self.session.flush()
        return config

    async def get(self, source_type: str, config_name: str) -> Optional[ThirdPartyConfigModel]:
        result = await self.session.execute(
            select(ThirdPartyConfigModel).where(
                and_(
                    ThirdPartyConfigModel.source_type == source_type,
                    ThirdPartyConfigModel.config_name == config_name,
                    ThirdPartyConfigModel.is_active == 1
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_by_source(self, source_type: str = None) -> List[ThirdPartyConfigModel]:
        query = select(ThirdPartyConfigModel).where(ThirdPartyConfigModel.is_active == 1)
        if source_type:
            query = query.where(ThirdPartyConfigModel.source_type == source_type)
        result = await self.session.execute(query.order_by(desc(ThirdPartyConfigModel.updated_at)))
        return result.scalars().all()

    async def deactivate(self, source_type: str, config_name: str) -> bool:
        config = await self.get(source_type, config_name)
        if not config:
            return False
        config.is_active = 0
        config.updated_at = datetime.now()
        await self.session.flush()
        return True


class StrategyParamRepository:
    """策略参数数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, strategy_id: str, param_name: str, param_value: str) -> StrategyParamModel:
        # 先删除旧值
        await self.session.execute(
            select(StrategyParamModel).where(
                and_(
                    StrategyParamModel.strategy_id == strategy_id,
                    StrategyParamModel.param_name == param_name
                )
            )
        )
        param = StrategyParamModel(
            strategy_id=strategy_id,
            param_name=param_name,
            param_value=param_value
        )
        self.session.add(param)
        await self.session.flush()
        return param

    async def get_by_strategy(self, strategy_id: str) -> List[StrategyParamModel]:
        result = await self.session.execute(
            select(StrategyParamModel).where(StrategyParamModel.strategy_id == strategy_id)
        )
        return result.scalars().all()


class OptimizationRunRepository:
    """优化运行数据仓库"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, run_data: Dict[str, Any]) -> OptimizationRunModel:
        run = OptimizationRunModel(**run_data)
        self.session.add(run)
        await self.session.flush()
        return run

    async def get_by_run_id(self, run_id: str) -> Optional[OptimizationRunModel]:
        result = await self.session.execute(
            select(OptimizationRunModel).where(OptimizationRunModel.run_id == run_id)
        )
        return result.scalar_one_or_none()

    async def get_by_symbol(self, symbol: str, limit: int = 20) -> List[OptimizationRunModel]:
        result = await self.session.execute(
            select(OptimizationRunModel)
            .where(OptimizationRunModel.symbol == symbol)
            .order_by(desc(OptimizationRunModel.created_at))
            .limit(limit)
        )
        return result.scalars().all()