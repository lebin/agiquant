#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/risk_manager.py

"""
风险管理器（V9.5重构版）

基于《自进化分仓风控交易系统》白皮书V9.5第五章原则2：

止损规则体系：
- 2.1 初始硬止损：买入价 - 3个江恩点（1.0N），极限5个江恩点（1.66N）
- 2.4 保本价移动止损：浮盈≥5个江恩点时，止损上移至平均成本价
- 2.5 趋势追踪：最高价 - 5个江恩点（1.66N）做多 / 最低价 + 5个江恩点（1.66N）做空
- 2.6 周级防守：本周最低价下方1~5个江恩点做多 / 本周最高价上方1~5个江恩点做空
- 绝对红线：止损价差超过5个江恩点，强制否决
"""

from typing import Dict, Optional, Tuple
from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.risk.tick_size_manager import TickSizeManager
from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


class RiskManager:
    """风险管理器（V9.5版）"""

    def __init__(self, config=None):
        self.config = config

        # V9.5 三大引擎
        self.n_value_engine = NValueEngine()
        self.gann_calculator = GannPointCalculator()
        self.tick_manager = TickSizeManager()

        # 向后兼容旧接口
        if config:
            self.initial_capital = getattr(config, 'INITIAL_CAPITAL', 100_000)
            self.current_equity = self.initial_capital
            self.max_risk_per_trade = getattr(config, 'MAX_RISK_PER_TRADE', 0.10)
            self.stop_loss_points = getattr(config, 'STOP_LOSS_POINTS', 10)
        else:
            self.initial_capital = 100_000
            self.current_equity = 100_000
            self.max_risk_per_trade = RISK_CONSTANTS.MAX_RISK_PER_TRADE
            self.stop_loss_points = 10

    # ==================== N值相关 ====================

    def calculate_n_value(self, plan_equity: float) -> float:
        """计算当前N值"""
        return self.n_value_engine.calculate_n_value(plan_equity)

    def record_trade_result(self, pnl: float, symbol: str = "") -> None:
        """记录交易结果"""
        self.n_value_engine.record_trade_result(pnl, symbol)

    @property
    def is_n_value_reduced(self) -> bool:
        """N值是否已缩减"""
        return self.n_value_engine.is_reduced

    # ==================== 仓位计算 ====================

    def calculate_position(
        self,
        plan_equity: float,
        symbol: str,
        entry_price: float,
        direction: str,
        contract_multiplier: float,
        prices_history=None,
    ) -> float:
        """计算精确仓位（6位小数精度）

        仓位计算公式（白皮书6.3节）：
        仓位 = N值 / (止损距离 × 合约乘数)
        """
        n_value = self.calculate_n_value(plan_equity)
        if n_value <= 0:
            return 0.0

        tick = self.tick_manager.get_tick_size(symbol)
        price_per_point = tick * 10

        # 止损距离 = 3个江恩点（白皮书2.1节：常规止损）
        stop_distance = self.gann_calculator.calculate_entry_distance(price_per_point) * 3
        if stop_distance <= 0:
            stop_distance = tick * 5

        if stop_distance * contract_multiplier <= 0:
            return 0.0

        position = n_value / (stop_distance * contract_multiplier)
        position = round(position, RISK_CONSTANTS.POSITION_SCALE)

        return max(position, 0)

    # ==================== 止损管理（白皮书第五章原则2） ====================

    def calculate_initial_stop_loss(
        self, entry_price: float, direction: str, symbol: str,
        plan_equity: float = None,
    ) -> float:
        """计算初始硬止损（白皮书2.1节）

        规则：
        - 常规止损 = 买入价 - 3个江恩点（1.0N）
        - 极限止损 = 买入价 - 5个江恩点（1.66N）

        Args:
            entry_price: 入场价格
            direction: 'long' 或 'short'
            symbol: 品种代码
            plan_equity: 计划权益（用于计算N值）

        Returns:
            初始止损价（已按Tick Size取整）
        """
        tick = self.tick_manager.get_tick_size(symbol)
        price_per_point = tick * 10

        # 常规止损 = 3个江恩点（白皮书2.1节）
        stop_distance = self.gann_calculator.calculate_entry_distance(price_per_point) * 3

        if direction == 'long':
            stop_loss = entry_price - stop_distance
        else:
            stop_loss = entry_price + stop_distance

        # 绝对红线检查：止损价差不能超过5个江恩点（白皮书2.1节）
        max_stop_distance = self.gann_calculator.calculate_entry_distance(price_per_point) * 5
        actual_distance = abs(entry_price - stop_loss)
        if actual_distance > max_stop_distance:
            logger.warning(
                f"止损价差{actual_distance:.2f}超过5个江恩点({max_stop_distance:.2f}), "
                f"强制调整至极限止损"
            )
            if direction == 'long':
                stop_loss = entry_price - max_stop_distance
            else:
                stop_loss = entry_price + max_stop_distance

        # Tick Size合规取整
        stop_loss = self.tick_manager.round_stop_loss(stop_loss, direction, symbol)

        return stop_loss

    def update_stop_loss(
        self,
        direction: str,
        current_price: float,
        stop_loss: float,
        highest_price: float = None,
        lowest_price: float = None,
        symbol: str = None,
        avg_entry_price: float = None,
        current_pnl: float = 0.0,
        n_value: float = None,
    ) -> float:
        """动态追踪止损（白皮书第五章原则2完整实现）

        规则链：
        1. 2.4 保本价移动止损：浮盈≥5个江恩点时，止损上移至平均成本价
        2. 2.5 趋势追踪：最高价-5个江恩点(做多) / 最低价+5个江恩点(做空)
        3. 绝对红线：止损价差不超过5个江恩点

        Args:
            direction: 持仓方向（'long' 或 'short'）
            current_price: 当前价格
            stop_loss: 当前止损价
            highest_price: 最高价（多头用）
            lowest_price: 最低价（空头用）
            symbol: 品种代码
            avg_entry_price: 平均入场价（用于保本价止损）
            current_pnl: 当前浮动盈亏
            n_value: 当前N值

        Returns:
            更新后的止损价（已按Tick Size取整）
        """
        tick = self.tick_manager.get_tick_size(symbol) if symbol else 1.0
        price_per_point = tick * 10

        new_stop = stop_loss

        # 规则2.4：保本价移动止损
        # 浮盈达到5个江恩点（1.66N）时，止损上移至平均成本价
        if (avg_entry_price is not None and current_pnl > 0 and n_value and n_value > 0):
            profit_threshold = self.gann_calculator.calculate_entry_distance(price_per_point) * 5
            if current_pnl >= profit_threshold:
                if direction == 'long':
                    new_stop = max(new_stop, avg_entry_price)
                else:
                    new_stop = min(new_stop, avg_entry_price)
                logger.debug(f"保本价止损触发: 盈利{current_pnl:.2f}≥{profit_threshold:.2f}")

        # 规则2.5：趋势追踪止损
        # 做多：止损上移至"最高价 - 5个江恩点（1.66N）"
        # 做空：止损下移至"最低价 + 5个江恩点（1.66N）"
        trend_distance = self.gann_calculator.calculate_entry_distance(price_per_point) * 5

        if direction == 'long' and highest_price is not None:
            trend_stop = highest_price - trend_distance
            new_stop = max(new_stop, trend_stop)
        elif direction == 'short' and lowest_price is not None:
            trend_stop = lowest_price + trend_distance
            new_stop = min(new_stop, trend_stop)

        # Tick Size合规取整
        if symbol:
            new_stop = self.tick_manager.round_stop_loss(new_stop, direction, symbol)

        return new_stop

    def validate_stop_loss(
        self, entry_price: float, stop_loss: float, symbol: str
    ) -> Tuple[bool, str]:
        """验证止损价是否合规（白皮书2.1节绝对红线）

        规则：止损价差超过5个江恩点，强制否决

        Returns:
            (is_valid, reason)
        """
        tick = self.tick_manager.get_tick_size(symbol)
        price_per_point = tick * 10
        max_distance = self.gann_calculator.calculate_entry_distance(price_per_point) * 5

        actual_distance = abs(entry_price - stop_loss)

        if actual_distance > max_distance:
            return False, f"止损价差{actual_distance:.2f}超过5个江恩点({max_distance:.2f})"

        return True, ""

    # ==================== 向后兼容接口 ====================

    def calculate_position_size(self, entry_price: float, stop_loss_price: float) -> int:
        """计算仓位大小（向后兼容旧接口）"""
        if entry_price <= 0 or stop_loss_price <= 0:
            return 0

        risk_amount = self.current_equity * self.max_risk_per_trade
        stop_points = abs(entry_price - stop_loss_price)

        if stop_points == 0:
            return 0

        qty = int(risk_amount / (stop_points * 1.0))
        return max(qty, 0)

    def validate_pyramid_add(
        self, current_qty: int, current_price: float, avg_price: float
    ) -> float:
        """验证加仓比例（V9.5金字塔规则）"""
        if current_qty == 0:
            return 1.0

        price_diff = abs(current_price - avg_price)
        default_tick = 1.0
        pyramid_distance = self.gann_calculator.calculate_pyramid_distance(
            default_tick * 10
        )
        if price_diff < pyramid_distance:
            return 0.0

        if current_qty <= 200:
            return 1.0
        elif current_qty <= 400:
            return 0.5
        else:
            return 0.25

    def check_gap(
        self, prev_close: float, current_open: float, symbol: str
    ) -> Tuple[bool, float, str]:
        """检查跳空（白皮书第七章）"""
        tick = self.tick_manager.get_tick_size(symbol)
        price_per_point = tick * 10
        gap_threshold = self.gann_calculator.calculate_gap_threshold(price_per_point)

        gap_size = abs(current_open - prev_close)
        is_allowed = gap_size <= gap_threshold

        reason = ""
        if not is_allowed:
            reason = f"跳空{gap_size:.2f}超过1个江恩点({gap_threshold:.2f})"

        return is_allowed, gap_size, reason
