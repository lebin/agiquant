#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plan_manager.py

"""
计划管理器（ORM版）

负责：
1. 交易计划 CRUD
2. 子计划自动分仓（按权重）
3. 信号→计划匹配
4. 计划权益更新
"""

import json
import re
from datetime import datetime
from typing import List, Optional, Dict

from src.core.models.signal import TradingSignal
from src.core.utils.logger import logger


class PlanManager:
    """计划管理器（ORM版）

    使用示例：
        pm = PlanManager(db_session)
        plan = pm.create_plan(
            user_id="user1",
            name="期货策略计划",
            initial_capital=1_000_000,
            strategy_ids=["s01", "s10"],
            sub_plan_configs=[
                {"name": "期货子计划", "weight": 0.6, "markets": ["futures"]},
                {"name": "股票子计划", "weight": 0.4, "markets": ["a_stock"]},
            ],
        )
    """

    def __init__(self, db_session=None):
        self.db = db_session

    def create_plan(
        self,
        user_id: str,
        name: str,
        initial_capital: float,
        strategy_ids: List[str] = None,
        mode: str = "simulation",
        sub_plan_configs: List[Dict] = None,
        account_id: str = None,
    ):
        """创建计划并自动分仓

        Args:
            user_id: 用户ID
            name: 计划名称
            initial_capital: 初始资金
            strategy_ids: 绑定的策略ID列表
            mode: 执行模式（backtest/simulation/live）
            sub_plan_configs: 子计划配置列表
            account_id: 关联资金账户ID

        Returns:
            创建的计划对象
        """
        from src.core.storage.orm.models import TradePlanModel, SubPlanModel
        from uuid import uuid4

        plan_id = str(uuid4())
        plan = TradePlanModel(
            id=plan_id,
            user_id=user_id,
            name=name,
            initial_capital=initial_capital,
            current_equity=initial_capital,
            strategy_ids=json.dumps(strategy_ids or []),
            mode=mode,
            account_id=account_id,
        )
        self.db.add(plan)

        # 自动分仓
        if sub_plan_configs:
            self._auto_split(plan, sub_plan_configs)
        else:
            # 默认：创建一个全市场子计划
            self._auto_split(plan, [{"name": "默认子计划", "weight": 1.0, "markets": []}])

        self.db.commit()
        logger.info(f"计划已创建: {plan_id}, 名称={name}, 资金={initial_capital}")
        return plan

    def _auto_split(self, plan, configs: List[Dict]) -> None:
        """按权重自动分配资金到子计划"""
        from src.core.storage.orm.models import SubPlanModel
        from uuid import uuid4

        total_weight = sum(c.get("weight", 1.0) for c in configs)
        if total_weight <= 0:
            total_weight = 1.0

        for cfg in configs:
            w = cfg.get("weight", 1.0)
            alloc = plan.initial_capital * (w / total_weight)
            sp = SubPlanModel(
                id=str(uuid4()),
                plan_id=plan.id,
                name=cfg["name"],
                allocated_capital=alloc,
                current_equity=alloc,
                weight=w,
                assigned_markets=json.dumps(cfg.get("markets", [])),
            )
            self.db.add(sp)
            logger.debug(f"子计划创建: {cfg['name']}, 资金={alloc:.2f}")

    def get_plan(self, plan_id: str):
        """获取计划"""
        from src.core.storage.orm.models import TradePlanModel
        return self.db.query(TradePlanModel).filter(
            TradePlanModel.id == plan_id
        ).first()

    def list_plans(self, user_id: str, status: str = None) -> List:
        """列出用户的所有计划"""
        from src.core.storage.orm.models import TradePlanModel
        query = self.db.query(TradePlanModel).filter(
            TradePlanModel.user_id == user_id
        )
        if status:
            query = query.filter(TradePlanModel.status == status)
        return query.all()

    def match_signal(self, signal: TradingSignal):
        """为信号匹配最合适的计划

        匹配规则：
        1. 遍历用户所有 active 状态的交易计划
        2. 检查策略ID匹配
        3. 检查品种白名单
        4. 返回第一个匹配的计划
        """
        from src.core.storage.orm.models import TradePlanModel

        plans = self.db.query(TradePlanModel).filter(
            TradePlanModel.status == "active",
        ).all()

        for plan in plans:
            # 检查策略ID匹配
            strategy_ids = json.loads(plan.strategy_ids or "[]")
            if strategy_ids and signal.strategy_id not in strategy_ids:
                continue
            # 检查品种白名单
            symbol_filter = json.loads(plan.symbol_filter or "[]")
            if symbol_filter and signal.symbol not in symbol_filter:
                continue
            return plan

        return None

    def find_sub_plan(self, plan_id: str, symbol: str):
        """为品种找到合适的子计划（市场匹配）"""
        from src.core.storage.orm.models import SubPlanModel

        subs = self.db.query(SubPlanModel).filter(
            SubPlanModel.plan_id == plan_id,
            SubPlanModel.status == "active",
        ).all()

        market = self._detect_market(symbol)
        for sp in subs:
            markets = json.loads(sp.assigned_markets or "[]")
            if not markets or market in markets:
                return sp

        return subs[0] if subs else None

    def update_equity(self, plan_id: str, pnl: float) -> None:
        """成交后更新计划和子计划权益"""
        from src.core.storage.orm.models import TradePlanModel

        plan = self.db.query(TradePlanModel).filter(
            TradePlanModel.id == plan_id
        ).first()
        if plan:
            plan.current_equity += pnl
            plan.updated_at = datetime.now()
            self.db.commit()

    def start_plan(self, plan_id: str) -> bool:
        """启动计划"""
        from src.core.storage.orm.models import TradePlanModel

        plan = self.db.query(TradePlanModel).filter(
            TradePlanModel.id == plan_id
        ).first()
        if not plan:
            return False
        plan.status = "active"
        plan.updated_at = datetime.now()
        self.db.commit()
        logger.info(f"计划已启动: {plan_id}")
        return True

    def pause_plan(self, plan_id: str) -> bool:
        """暂停计划"""
        from src.core.storage.orm.models import TradePlanModel

        plan = self.db.query(TradePlanModel).filter(
            TradePlanModel.id == plan_id
        ).first()
        if not plan:
            return False
        plan.status = "paused"
        plan.updated_at = datetime.now()
        self.db.commit()
        logger.info(f"计划已暂停: {plan_id}")
        return True

    def terminate_plan(self, plan_id: str) -> bool:
        """终止计划"""
        from src.core.storage.orm.models import TradePlanModel

        plan = self.db.query(TradePlanModel).filter(
            TradePlanModel.id == plan_id
        ).first()
        if not plan:
            return False
        plan.status = "terminated"
        plan.updated_at = datetime.now()
        self.db.commit()
        logger.info(f"计划已终止: {plan_id}")
        return True

    def _detect_market(self, symbol: str) -> str:
        """根据品种代码判断市场"""
        s = symbol.upper()
        if re.match(r'^[A-Z]+\d+$', s):
            return "futures"
        if re.match(r'^\d{6}$', s):
            return "a_stock"
        if s.startswith("ZS_"):
            return "index"
        return "unknown"


class InMemoryPlanManager:
    """回测用内存版计划管理器

    不依赖数据库，所有数据存储在内存中。
    用于回测场景，性能优先。
    """

    def __init__(self):
        self._plans: Dict[str, dict] = {}
        self._sub_plans: Dict[str, list] = {}

    def create_plan(
        self,
        user_id: str,
        name: str,
        initial_capital: float,
        strategy_ids: List[str] = None,
        mode: str = "backtest",
        sub_plan_configs: List[Dict] = None,
        **kwargs,
    ) -> dict:
        """创建计划"""
        from uuid import uuid4

        plan_id = str(uuid4())
        plan = {
            "id": plan_id,
            "user_id": user_id,
            "name": name,
            "initial_capital": initial_capital,
            "current_equity": initial_capital,
            "strategy_ids": strategy_ids or [],
            "mode": mode,
            "status": "active",
        }
        self._plans[plan_id] = plan

        # 自动分仓
        configs = sub_plan_configs or [{"name": "默认子计划", "weight": 1.0, "markets": []}]
        total_weight = sum(c.get("weight", 1.0) for c in configs)
        self._sub_plans[plan_id] = []
        for cfg in configs:
            w = cfg.get("weight", 1.0)
            alloc = initial_capital * (w / total_weight) if total_weight > 0 else 0
            sp = {
                "id": str(uuid4()),
                "plan_id": plan_id,
                "name": cfg["name"],
                "allocated_capital": alloc,
                "current_equity": alloc,
                "weight": w,
                "assigned_markets": cfg.get("markets", []),
            }
            self._sub_plans[plan_id].append(sp)

        return plan

    def get_plan(self, plan_id: str) -> Optional[dict]:
        return self._plans.get(plan_id)

    def match_signal(self, signal: TradingSignal) -> Optional[dict]:
        """为信号匹配计划"""
        for plan in self._plans.values():
            if plan["status"] != "active":
                continue
            strategy_ids = plan.get("strategy_ids", [])
            if strategy_ids and signal.strategy_id not in strategy_ids:
                continue
            return plan
        return None

    def find_sub_plan(self, plan_id: str, symbol: str) -> Optional[dict]:
        """为品种找到子计划"""
        subs = self._sub_plans.get(plan_id, [])
        if not subs:
            return None
        market = self._detect_market(symbol)
        for sp in subs:
            markets = sp.get("assigned_markets", [])
            if not markets or market in markets:
                return sp
        return subs[0]

    def validate_market_access(self, sub_plan_id: str, symbol: str) -> bool:
        """验证子计划是否有权交易该品种"""
        for plan_subs in self._sub_plans.values():
            for sp in plan_subs:
                if sp["id"] == sub_plan_id:
                    markets = sp.get("assigned_markets", [])
                    if not markets:
                        return True
                    market = self._detect_market(symbol)
                    return market in markets
        return False

    def update_equity(self, plan_id: str, pnl: float) -> None:
        plan = self._plans.get(plan_id)
        if plan:
            plan["current_equity"] += pnl

    def _detect_market(self, symbol: str) -> str:
        s = symbol.upper()
        if re.match(r'^[A-Z]+\d+$', s):
            return "futures"
        if re.match(r'^\d{6}$', s):
            return "a_stock"
        if s.startswith("ZS_"):
            return "index"
        return "unknown"
