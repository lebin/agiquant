#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/pyramid_manager.py

"""
金字塔加仓管理器

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
- 加仓间距：5个江恩点
- 超过4次后每次手数减半
- 反转头寸机制
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class PyramidLevel:
    """金字塔加仓层级"""
    level: int                   # 层级（1=首仓）
    entry_price: float           # 入场价格
    quantity: float              # 加仓数量
    gann_points_distance: float  # 距首仓的江恩点距离


class PyramidManager:
    """金字塔加仓管理器

    核心规则：
    - 加仓间距：5个江恩点
    - 超过4次后每次手数减半
    - 反转头寸机制

    使用示例：
        manager = PyramidManager()
        can_add = manager.can_add_position(
            symbol="jm2609",
            current_price=1300,
            last_entry_price=1280,
            price_per_point=10,
        )
        if can_add:
            qty = manager.calculate_add_quantity("jm2609", base_quantity=10)
    """

    def __init__(self, gann_calculator: Optional[GannPointCalculator] = None):
        self.gann_calculator = gann_calculator or GannPointCalculator()
        self._pyramid_levels: Dict[str, List[PyramidLevel]] = {}

    def can_add_position(
        self,
        symbol: str,
        current_price: float,
        last_entry_price: float,
        price_per_point: float,
    ) -> bool:
        """检查是否满足加仓间距

        Args:
            symbol: 品种代码
            current_price: 当前价格
            last_entry_price: 上次入场价格
            price_per_point: 每个江恩点对应的价格

        Returns:
            是否允许加仓
        """
        distance = abs(current_price - last_entry_price)
        required_distance = self.gann_calculator.calculate_pyramid_distance(
            price_per_point
        )

        if distance < required_distance:
            logger.debug(
                f"加仓间距不足: {symbol}, 价格差={distance:.2f}, "
                f"需要={required_distance:.2f}"
            )
            return False

        return True

    def calculate_add_quantity(
        self,
        symbol: str,
        base_quantity: float,
    ) -> float:
        """计算加仓数量

        规则：
        - 前4次加仓：保持基础手数
        - 第5次起：每次手数减半

        Args:
            symbol: 品种代码
            base_quantity: 基础手数

        Returns:
            加仓数量
        """
        level = len(self._pyramid_levels.get(symbol, []))

        if level < RISK_CONSTANTS.PYRAMID_REDUCE_AFTER_LEVEL:
            return base_quantity

        # 超过4次后每次减半
        reductions = level - RISK_CONSTANTS.PYRAMID_REDUCE_AFTER_LEVEL + 1
        return base_quantity * (RISK_CONSTANTS.PYRAMID_REDUCE_RATIO ** reductions)

    def add_pyramid_level(
        self,
        symbol: str,
        entry_price: float,
        quantity: float,
        price_per_point: float,
    ) -> PyramidLevel:
        """添加金字塔层级

        Args:
            symbol: 品种代码
            entry_price: 入场价格
            quantity: 加仓数量
            price_per_point: 每个江恩点对应的价格

        Returns:
            新增的层级
        """
        if symbol not in self._pyramid_levels:
            self._pyramid_levels[symbol] = []

        levels = self._pyramid_levels[symbol]
        level_num = len(levels) + 1

        # 计算距首仓的江恩点距离
        if levels:
            first_entry = levels[0].entry_price
            gann_distance = abs(entry_price - first_entry) / price_per_point
        else:
            gann_distance = 0.0

        pyramid_level = PyramidLevel(
            level=level_num,
            entry_price=entry_price,
            quantity=quantity,
            gann_points_distance=gann_distance,
        )
        levels.append(pyramid_level)

        logger.info(
            f"金字塔加仓: {symbol} Level={level_num}, "
            f"价格={entry_price:.2f}, 数量={quantity:.2f}"
        )

        return pyramid_level

    def get_pyramid_levels(self, symbol: str) -> List[PyramidLevel]:
        """获取品种的金字塔层级"""
        return list(self._pyramid_levels.get(symbol, []))

    def get_total_quantity(self, symbol: str) -> float:
        """获取品种的总持仓量"""
        return sum(
            level.quantity
            for level in self._pyramid_levels.get(symbol, [])
        )

    def get_average_entry_price(self, symbol: str) -> float:
        """获取品种的加权平均入场价"""
        levels = self._pyramid_levels.get(symbol, [])
        if not levels:
            return 0.0

        total_value = sum(level.entry_price * level.quantity for level in levels)
        total_qty = sum(level.quantity for level in levels)

        return total_value / total_qty if total_qty > 0 else 0.0

    def clear_symbol(self, symbol: str) -> None:
        """清除品种的金字塔记录"""
        self._pyramid_levels.pop(symbol, None)

    def clear_all(self) -> None:
        """清除所有金字塔记录"""
        self._pyramid_levels.clear()
