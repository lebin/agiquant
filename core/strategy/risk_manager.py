#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


from typing import Dict, Optional
from core.utils.logger import logger

class RiskManager:
    """风险管理器"""
    
    def __init__(self, config):
        self.config = config
        self.initial_capital = config.INITIAL_CAPITAL
        self.current_equity = config.INITIAL_CAPITAL
        self.max_risk_per_trade = config.MAX_RISK_PER_TRADE
        self.stop_loss_points = config.STOP_LOSS_POINTS
        
    def calculate_position_size(self, entry_price: float, stop_loss_price: float) -> int:
        """计算仓位大小"""
        if entry_price <= 0 or stop_loss_price <= 0:
            return 0
            
        risk_amount = self.current_equity * self.max_risk_per_trade
        stop_points = abs(entry_price - stop_loss_price)
        if stop_points == 0:
            return 0
            
        qty = int(risk_amount / (stop_points * 1.0))
        return max(qty, 0)
        
    def validate_pyramid_add(self, current_qty: int, current_price: float, avg_price: float) -> float:
        """验证加仓比例"""
        if current_qty == 0:
            return 1.0
            
        # 金字塔加仓递减
        if current_qty <= 200:
            return 1.0
        elif current_qty <= 400:
            return 0.5
        else:
            return 0.25
            
    def update_stop_loss(self, direction: str, current_price: float, 
                        stop_loss: float, highest_price: float = None,
                        lowest_price: float = None) -> float:
        """动态追踪止损"""
        if direction == 'long' and highest_price:
            new_stop = max(stop_loss, highest_price - self.stop_loss_points)
        elif direction == 'short' and lowest_price:
            new_stop = min(stop_loss, lowest_price + self.stop_loss_points)
        else:
            new_stop = stop_loss
        return new_stop