#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/n_value_engine.py

"""
N值动态计算引擎

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
- N值 = 计划总权益 × 10%
- 连续亏损2~3笔后，N值自动缩减为总权益的5%
- N值是仓位计算的基础单位
- 3个江恩点 = 1个N值
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class TradeResult:
    """交易结果记录"""
    pnl: float                    # 盈亏金额
    symbol: str = ""              # 品种代码
    timestamp: datetime = field(default_factory=datetime.now)
    is_win: bool = False          # 是否盈利


class NValueEngine:
    """N值动态计算引擎

    核心职责：
    1. 根据计划总权益计算当前N值
    2. 跟踪连续亏损次数，触发N值缩减
    3. 提供N值查询接口供仓位计算使用

    使用示例：
        engine = NValueEngine()
        n_value = engine.calculate_n_value(plan_equity=1_000_000)
        # n_value = 100_000 (10%)

        engine.record_trade_result(pnl=-5000)
        engine.record_trade_result(pnl=-3000)
        # 连续亏损2次，N值缩减
        n_value_reduced = engine.calculate_n_value(plan_equity=992_000)
        # n_value_reduced = 49_600 (5%)
    """

    def __init__(
        self,
        base_ratio: float = RISK_CONSTANTS.N_VALUE_BASE_RATIO,
        reduction_ratio: float = RISK_CONSTANTS.N_VALUE_REDUCTION_RATIO,
        consecutive_loss_threshold: int = RISK_CONSTANTS.N_VALUE_CONSECUTIVE_LOSS_THRESHOLD,
    ):
        self.base_ratio = base_ratio
        self.reduction_ratio = reduction_ratio
        self.consecutive_loss_threshold = consecutive_loss_threshold

        self._consecutive_losses: int = 0
        self._peak_equity: float = 0.0
        self._trade_history: List[TradeResult] = []
        self._is_reduced: bool = False

    def calculate_n_value(self, plan_equity: float) -> float:
        """计算当前N值

        Args:
            plan_equity: 计划总权益（所有子计划资金之和）

        Returns:
            当前N值金额（精确到2位小数）
        """
        if plan_equity <= 0:
            return 0.0

        ratio = self.reduction_ratio if self._is_reduced else self.base_ratio
        n_value = round(plan_equity * ratio, 2)

        logger.debug(
            f"N值计算: 权益={plan_equity:.2f}, 比例={ratio:.2%}, "
            f"N值={n_value:.2f}, 已缩减={self._is_reduced}"
        )
        return n_value

    def record_trade_result(self, pnl: float, symbol: str = "") -> None:
        """记录交易结果，更新连续亏损计数

        Args:
            pnl: 盈亏金额（正=盈利，负=亏损）
            symbol: 品种代码（可选）
        """
        result = TradeResult(
            pnl=pnl,
            symbol=symbol,
            is_win=pnl > 0,
        )
        self._trade_history.append(result)

        if pnl < 0:
            self._consecutive_losses += 1
            logger.info(
                f"连续亏损: {self._consecutive_losses}次, "
                f"阈值={self.consecutive_loss_threshold}"
            )
        else:
            if self._consecutive_losses > 0:
                logger.info(f"盈利重置连续亏损计数: {self._consecutive_losses} → 0")
            self._consecutive_losses = 0

        # 检查是否需要缩减N值
        was_reduced = self._is_reduced
        self._is_reduced = self._consecutive_losses >= self.consecutive_loss_threshold

        if self._is_reduced and not was_reduced:
            logger.warning(
                f"N值缩减触发: 连续亏损{self._consecutive_losses}次 ≥ 阈值{self.consecutive_loss_threshold}, "
                f"比例从{self.base_ratio:.0%}降至{self.reduction_ratio:.0%}"
            )

    def reset(self) -> None:
        """重置引擎状态"""
        self._consecutive_losses = 0
        self._is_reduced = False
        self._trade_history.clear()
        logger.info("N值引擎已重置")

    @property
    def is_reduced(self) -> bool:
        """N值是否已缩减"""
        return self._is_reduced

    @property
    def consecutive_losses(self) -> int:
        """当前连续亏损次数"""
        return self._consecutive_losses

    @property
    def current_ratio(self) -> float:
        """当前使用的N值比例"""
        return self.reduction_ratio if self._is_reduced else self.base_ratio

    @property
    def trade_count(self) -> int:
        """总交易次数"""
        return len(self._trade_history)

    @property
    def win_rate(self) -> float:
        """胜率"""
        if not self._trade_history:
            return 0.0
        wins = sum(1 for t in self._trade_history if t.is_win)
        return wins / len(self._trade_history)

    def get_stats(self) -> dict:
        """获取引擎统计信息"""
        total_pnl = sum(t.pnl for t in self._trade_history)
        wins = sum(1 for t in self._trade_history if t.is_win)
        losses = sum(1 for t in self._trade_history if not t.is_win)
        avg_win = (sum(t.pnl for t in self._trade_history if t.is_win) / wins
                   if wins > 0 else 0.0)
        avg_loss = (sum(t.pnl for t in self._trade_history if not t.is_win) / losses
                    if losses > 0 else 0.0)

        return {
            "base_ratio": self.base_ratio,
            "reduction_ratio": self.reduction_ratio,
            "current_ratio": self.current_ratio,
            "is_reduced": self._is_reduced,
            "consecutive_losses": self._consecutive_losses,
            "consecutive_loss_threshold": self.consecutive_loss_threshold,
            "trade_count": self.trade_count,
            "win_count": wins,
            "loss_count": losses,
            "win_rate": round(self.win_rate, 4),
            "total_pnl": round(total_pnl, 2),
            "avg_win": round(avg_win, 2),
            "avg_loss": round(avg_loss, 2),
        }
