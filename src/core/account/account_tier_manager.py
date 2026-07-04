#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/account/account_tier_manager.py

"""
三级账户进阶管理

基于《自进化分仓风控交易系统》白皮书V9.5。

三级账户体系：
- L1: 回测账号（仅回测，无资金限制）
- L2: 仿真账号（回测+仿真，权益上限50万）
- L3: 实盘账号（全部权限，按进阶评估）

进阶条件：
- L1→L2: 累计N值回测收益≥30%，最大回撤≤15%
- L2→L3: 累计仿真收益≥20%，最大回撤≤10%，连续3个月盈利
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional, Tuple, List

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


class AccountTier(str, Enum):
    """账户等级"""
    BACKTEST = "L1"      # 回测账号
    SIMULATION = "L2"    # 仿真账号
    LIVE = "L3"          # 实盘账号


@dataclass
class TierConfig:
    """等级配置"""
    max_capital: Optional[float]        # 权益上限（None=无限制）
    allowed_modes: List[str]            # 允许的操作模式
    max_positions: int                  # 最大持仓数
    max_daily_trades: int               # 最大日交易数


@dataclass
class TierLimits:
    """各等级限制配置"""
    L1 = TierConfig(
        max_capital=None,
        allowed_modes=["backtest"],
        max_positions=RISK_CONSTANTS.TIER_L1_MAX_POSITIONS,
        max_daily_trades=RISK_CONSTANTS.TIER_L1_MAX_DAILY_TRADES,
    )
    L2 = TierConfig(
        max_capital=RISK_CONSTANTS.TIER_L2_MAX_CAPITAL,
        allowed_modes=["backtest", "simulation"],
        max_positions=RISK_CONSTANTS.TIER_L2_MAX_POSITIONS,
        max_daily_trades=RISK_CONSTANTS.TIER_L2_MAX_DAILY_TRADES,
    )
    L3 = TierConfig(
        max_capital=None,
        allowed_modes=["backtest", "simulation", "live"],
        max_positions=RISK_CONSTANTS.TIER_L3_MAX_POSITIONS,
        max_daily_trades=RISK_CONSTANTS.TIER_L3_MAX_DAILY_TRADES,
    )


class AccountTierManager:
    """三级账户进阶管理

    核心规则：
    - 每级有独立的风控参数和资金限制
    - 进阶需通过评估引擎审核
    - 降级触发：L3连续亏损达阈值时降为L2，L2达阈值降为L1

    使用示例：
        manager = AccountTierManager()
        config = manager.get_tier_config(AccountTier.L1)
        can_trade = manager.validate_trade(AccountTier.L1, "simulation")
        # can_trade = False（L1不允许仿真）
    """

    TIER_ORDER = [AccountTier.BACKTEST, AccountTier.SIMULATION, AccountTier.LIVE]

    def __init__(self):
        self._tier_limits = TierLimits()

    def get_tier_config(self, tier: AccountTier) -> TierConfig:
        """获取等级配置"""
        if tier == AccountTier.BACKTEST:
            return self._tier_limits.L1
        elif tier == AccountTier.SIMULATION:
            return self._tier_limits.L2
        elif tier == AccountTier.LIVE:
            return self._tier_limits.L3
        return self._tier_limits.L1

    def validate_trade(self, tier: AccountTier, mode: str) -> bool:
        """验证交易模式是否允许

        Args:
            tier: 账户等级
            mode: 交易模式（backtest/simulation/live）

        Returns:
            是否允许
        """
        config = self.get_tier_config(tier)
        return mode in config.allowed_modes

    def validate_position_limit(self, tier: AccountTier, current_positions: int) -> bool:
        """验证持仓数是否超限"""
        config = self.get_tier_config(tier)
        return current_positions < config.max_positions

    def validate_daily_trades(self, tier: AccountTier, today_trades: int) -> bool:
        """验证日交易数是否超限"""
        config = self.get_tier_config(tier)
        return today_trades < config.max_daily_trades

    def validate_capital(self, tier: AccountTier, capital: float) -> bool:
        """验证资金是否超限"""
        config = self.get_tier_config(tier)
        if config.max_capital is None:
            return True
        return capital <= config.max_capital

    def can_advance(self, current_tier: AccountTier) -> Tuple[bool, Optional[AccountTier]]:
        """检查是否可以进阶

        Returns:
            (can_advance, next_tier)
        """
        idx = self.TIER_ORDER.index(current_tier)
        if idx < len(self.TIER_ORDER) - 1:
            return True, self.TIER_ORDER[idx + 1]
        return False, None

    def can_downgrade(self, current_tier: AccountTier) -> Tuple[bool, Optional[AccountTier]]:
        """检查是否需要降级

        Returns:
            (need_downgrade, lower_tier)
        """
        idx = self.TIER_ORDER.index(current_tier)
        if idx > 0:
            return True, self.TIER_ORDER[idx - 1]
        return False, None

    def get_next_tier(self, current_tier: AccountTier) -> Optional[AccountTier]:
        """获取下一个等级"""
        idx = self.TIER_ORDER.index(current_tier)
        if idx < len(self.TIER_ORDER) - 1:
            return self.TIER_ORDER[idx + 1]
        return None

    def get_prev_tier(self, current_tier: AccountTier) -> Optional[AccountTier]:
        """获取上一个等级"""
        idx = self.TIER_ORDER.index(current_tier)
        if idx > 0:
            return self.TIER_ORDER[idx - 1]
        return None
