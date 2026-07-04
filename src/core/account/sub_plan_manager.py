#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/account/sub_plan_manager.py

"""
内部动态子计划（MECU）管理

基于《自进化分仓风控交易系统》白皮书V9.5。

MECU = Money Enhanced Capital Unit
- 资金与标的完全解耦
- 子计划作为纯资金载体
- 子计划可以被分配到不同市场
- 子计划间资金完全隔离
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Set
from enum import Enum

from src.core.utils.logger import logger


class SubPlanStatus(str, Enum):
    """子计划状态"""
    ACTIVE = "active"
    PAUSED = "paused"
    TERMINATED = "terminated"


@dataclass
class SubPlan:
    """子计划（MECU - Money Enhanced Capital Unit）

    核心特征：
    - 资金与标的完全解耦
    - 子计划是纯资金载体，不绑定任何品种
    - 子计划可以被分配到不同市场
    """
    id: str                         # 子计划ID
    plan_id: str                    # 所属计划ID
    name: str                       # 子计划名称
    allocated_capital: float        # 分配资金
    current_equity: float           # 当前权益
    assigned_markets: Set[str] = field(default_factory=set)   # 分配的市场
    assigned_symbols: Set[str] = field(default_factory=set)   # 分配的品种
    market_allocations: Dict[str, float] = field(default_factory=dict)  # 市场资金分配
    status: SubPlanStatus = SubPlanStatus.ACTIVE
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def pnl(self) -> float:
        """盈亏金额"""
        return self.current_equity - self.allocated_capital

    @property
    def pnl_ratio(self) -> float:
        """盈亏比例"""
        if self.allocated_capital <= 0:
            return 0.0
        return self.pnl / self.allocated_capital


class SubPlanManager:
    """子计划管理器

    核心规则：
    - 一个计划包含多个子计划
    - 子计划间资金完全隔离
    - 子计划只能交易被分配市场中的标的

    使用示例：
        manager = SubPlanManager()
        sp = manager.create_sub_plan("plan_001", "期货子计划", 500000)
        manager.allocate_market(sp.id, "futures", 0.6)
        manager.allocate_market(sp.id, "a_stock", 0.4)
    """

    def __init__(self):
        self._sub_plans: Dict[str, SubPlan] = {}

    def create_sub_plan(
        self, plan_id: str, name: str, capital: float
    ) -> SubPlan:
        """创建子计划

        Args:
            plan_id: 所属计划ID
            name: 子计划名称
            capital: 分配资金

        Returns:
            创建的子计划
        """
        sp_id = f"{plan_id}_{name}_{len(self._sub_plans)}"
        sub_plan = SubPlan(
            id=sp_id,
            plan_id=plan_id,
            name=name,
            allocated_capital=capital,
            current_equity=capital,
        )
        self._sub_plans[sp_id] = sub_plan
        logger.info(f"子计划已创建: {sp_id}, 资金={capital:.2f}")
        return sub_plan

    def get_sub_plan(self, sub_plan_id: str) -> Optional[SubPlan]:
        """获取子计划"""
        return self._sub_plans.get(sub_plan_id)

    def list_sub_plans(self, plan_id: str) -> List[SubPlan]:
        """列出计划下的所有子计划"""
        return [sp for sp in self._sub_plans.values() if sp.plan_id == plan_id]

    def allocate_market(self, sub_plan_id: str, market: str, ratio: float) -> bool:
        """分配市场

        Args:
            sub_plan_id: 子计划ID
            market: 市场类型（futures/a_stock/us_stock等）
            ratio: 资金分配比例（0-1）

        Returns:
            是否成功
        """
        sp = self._sub_plans.get(sub_plan_id)
        if not sp:
            logger.warning(f"子计划不存在: {sub_plan_id}")
            return False

        if ratio < 0 or ratio > 1:
            logger.warning(f"分配比例无效: {ratio}")
            return False

        sp.assigned_markets.add(market)
        sp.market_allocations[market] = ratio
        sp.updated_at = datetime.now()
        logger.info(f"市场分配: {sub_plan_id} → {market} ({ratio:.0%})")
        return True

    def allocate_symbol(self, sub_plan_id: str, symbol: str) -> bool:
        """分配品种"""
        sp = self._sub_plans.get(sub_plan_id)
        if not sp:
            return False
        sp.assigned_symbols.add(symbol)
        sp.updated_at = datetime.now()
        return True

    def validate_market_access(self, sub_plan_id: str, symbol: str) -> bool:
        """验证子计划是否有权交易该品种

        规则：品种所属市场必须在子计划的分配市场中
        """
        sp = self._sub_plans.get(sub_plan_id)
        if not sp:
            return False

        # 如果没有分配任何市场，允许所有
        if not sp.assigned_markets:
            return True

        # 根据品种代码判断市场
        market = self._get_market_for_symbol(symbol)
        return market in sp.assigned_markets

    def _get_market_for_symbol(self, symbol: str) -> str:
        """根据品种代码判断所属市场"""
        symbol_upper = symbol.upper()

        # 期货：包含字母+数字的格式
        import re
        if re.match(r'^[A-Z]+\d+$', symbol_upper):
            return "futures"

        # 股票：6位数字
        if re.match(r'^\d{6}$', symbol_upper):
            return "a_stock"

        # 指数
        if symbol_upper.startswith('ZS_'):
            return "index"

        return "unknown"

    def get_plan_equity(self, plan_id: str) -> float:
        """获取计划总权益（所有子计划之和）"""
        return sum(
            sp.current_equity
            for sp in self._sub_plans.values()
            if sp.plan_id == plan_id and sp.status == SubPlanStatus.ACTIVE
        )

    def update_equity(self, sub_plan_id: str, new_equity: float) -> bool:
        """更新子计划权益"""
        sp = self._sub_plans.get(sub_plan_id)
        if not sp:
            return False
        sp.current_equity = new_equity
        sp.updated_at = datetime.now()
        return True

    def pause_sub_plan(self, sub_plan_id: str) -> bool:
        """暂停子计划"""
        sp = self._sub_plans.get(sub_plan_id)
        if not sp:
            return False
        sp.status = SubPlanStatus.PAUSED
        sp.updated_at = datetime.now()
        logger.info(f"子计划已暂停: {sub_plan_id}")
        return True

    def terminate_sub_plan(self, sub_plan_id: str) -> bool:
        """终止子计划"""
        sp = self._sub_plans.get(sub_plan_id)
        if not sp:
            return False
        sp.status = SubPlanStatus.TERMINATED
        sp.updated_at = datetime.now()
        logger.info(f"子计划已终止: {sub_plan_id}")
        return True
