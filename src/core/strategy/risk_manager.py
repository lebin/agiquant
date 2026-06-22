#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/risk_manager.py

"""
风险管理器

功能：
1. 计算仓位大小（基于风险比例）
2. 验证加仓比例（金字塔加仓）
3. 动态追踪止损

设计原则：
- 单笔风险不超过总资金的5%
- 金字塔加仓：持仓越大，加仓比例越小
- 动态止损：随价格上涨/下跌移动止损位
"""

from typing import Dict, Optional
from src.core.utils.logger import logger


class RiskManager:
    """风险管理器"""

    def __init__(self, config):
        """
        初始化风险管理器

        Args:
            config: 配置对象（包含 INITIAL_CAPITAL, MAX_RISK_PER_TRADE, STOP_LOSS_POINTS）
        """
        self.config = config
        self.initial_capital = config.INITIAL_CAPITAL
        self.current_equity = config.INITIAL_CAPITAL
        self.max_risk_per_trade = config.MAX_RISK_PER_TRADE
        self.stop_loss_points = config.STOP_LOSS_POINTS

    def calculate_position_size(self, entry_price: float, stop_loss_price: float) -> int:
        """
        计算仓位大小

        Args:
            entry_price: 入场价格
            stop_loss_price: 止损价格

        Returns:
            建议仓位数量
        """
        if entry_price <= 0 or stop_loss_price <= 0:
            return 0

        risk_amount = self.current_equity * self.max_risk_per_trade
        stop_points = abs(entry_price - stop_loss_price)

        if stop_points == 0:
            return 0

        qty = int(risk_amount / (stop_points * 1.0))
        return max(qty, 0)

    def validate_pyramid_add(self, current_qty: int, current_price: float, avg_price: float) -> float:
        """
        验证加仓比例（金字塔加仓）

        Args:
            current_qty: 当前持仓数量
            current_price: 当前价格
            avg_price: 持仓均价

        Returns:
            加仓比例（0-1之间）
        """
        if current_qty == 0:
            return 1.0

        # 金字塔加仓：持仓越大，加仓比例越小
        if current_qty <= 200:
            return 1.0
        elif current_qty <= 400:
            return 0.5
        else:
            return 0.25

    def update_stop_loss(self, direction: str, current_price: float,
                        stop_loss: float, highest_price: float = None,
                        lowest_price: float = None) -> float:
        """
        动态追踪止损

        Args:
            direction: 持仓方向（'long' 或 'short'）
            current_price: 当前价格
            stop_loss: 当前止损价
            highest_price: 最高价（多头用）
            lowest_price: 最低价（空头用）

        Returns:
            更新后的止损价
        """
        if direction == 'long' and highest_price is not None:
            new_stop = max(stop_loss, highest_price - self.stop_loss_points)
        elif direction == 'short' and lowest_price is not None:
            new_stop = min(stop_loss, lowest_price + self.stop_loss_points)
        else:
            new_stop = stop_loss

        return new_stop