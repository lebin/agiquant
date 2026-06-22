#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/position_manager.py

"""
模拟持仓管理器（回测用）

功能：
1. 持仓更新（开仓/平仓）
2. 持仓价格更新
3. 总权益计算

设计原则：
- 支持多头和空头
- 手续费自动计算
- 保证金计算（简化）
"""

from typing import Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SimPosition:
    """模拟持仓"""
    symbol: str
    quantity: float
    avg_price: float
    current_price: float = 0
    unrealized_pnl: float = 0
    realized_pnl: float = 0


class PositionManager:
    """模拟持仓管理器（回测用）"""

    def __init__(self, initial_capital: float = 100000.0):
        """
        初始化持仓管理器

        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions: Dict[str, SimPosition] = {}

    def update(self, symbol: str, side: str, quantity: float, price: float) -> Tuple[float, float]:
        """
        更新持仓

        Args:
            symbol: 品种代码
            side: 方向（'buy' 或 'sell'）
            quantity: 数量
            price: 价格

        Returns:
            (pnl, commission) 盈亏和手续费
        """
        commission = quantity * price * 0.0001  # 简化手续费

        if side == 'buy':
            if symbol in self.positions:
                pos = self.positions[symbol]
                total_qty = pos.quantity + quantity
                total_cost = pos.avg_price * pos.quantity + price * quantity
                pos.quantity = total_qty
                pos.avg_price = total_cost / total_qty
            else:
                self.positions[symbol] = SimPosition(
                    symbol=symbol,
                    quantity=quantity,
                    avg_price=price
                )
            self.cash -= price * quantity + commission
            return 0, commission

        else:  # sell
            if symbol not in self.positions or self.positions[symbol].quantity < quantity:
                return 0, commission

            pos = self.positions[symbol]
            pnl = (price - pos.avg_price) * quantity
            pos.quantity -= quantity
            pos.realized_pnl += pnl
            self.cash += price * quantity - commission

            if pos.quantity <= 0:
                del self.positions[symbol]

            return pnl, commission

    def update_price(self, symbol: str, current_price: float) -> None:
        """更新持仓市价"""
        if symbol in self.positions:
            pos = self.positions[symbol]
            pos.current_price = current_price
            pos.unrealized_pnl = (current_price - pos.avg_price) * pos.quantity

    def get_total_equity(self) -> float:
        """获取总权益"""
        market_value = sum(
            pos.quantity * (pos.current_price if pos.current_price > 0 else pos.avg_price)
            for pos in self.positions.values()
        )
        return self.cash + market_value

    def get_positions(self) -> Dict[str, SimPosition]:
        """获取所有持仓"""
        return self.positions