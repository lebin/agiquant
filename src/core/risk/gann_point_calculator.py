#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/gann_point_calculator.py

"""
江恩点数换算体系

基于《自进化分仓风控交易系统》白皮书V9.5。

核心公式：
- 3个江恩点 = 1个N值
- 1个江恩点 = N值 / 3
- 加仓间距 = 5个江恩点
- 跳空否决阈值 = 1个江恩点
"""

from dataclasses import dataclass
from typing import Optional

from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


@dataclass
class GannPointConfig:
    """单个品种的江恩点配置"""
    symbol: str                     # 品种代码
    tick_size: float                 # Tick Size
    price_per_gann_point: float      # 每个江恩点对应的价格
    contract_multiplier: float = 1.0 # 合约乘数


class GannPointCalculator:
    """江恩点数换算体系

    核心职责：
    1. 将N值换算为江恩点数
    2. 将江恩点数换算为价格距离
    3. 计算加仓间距、跳空否决阈值等

    使用示例：
        calc = GannPointCalculator()
        # 假设N值=100000，品种螺纹钢(rbx)，每个江恩点=10元
        gann_points = calc.n_value_to_gann_points(100000, 10)
        # gann_points = 10000 (100000/10=10000个江恩点)

        price_distance = calc.gann_points_to_price(5, 10)
        # price_distance = 50 (5个江恩点 × 10元/点)
    """

    def __init__(self):
        self._config_cache: dict = {}

    def n_value_to_gann_points(
        self, n_value: float, price_per_point: float
    ) -> float:
        """N值换算为江恩点数

        Args:
            n_value: N值金额
            price_per_point: 每个江恩点对应的价格（由品种决定）

        Returns:
            江恩点数
        """
        if price_per_point <= 0:
            return 0.0
        return n_value / price_per_point

    def gann_points_to_price(
        self, gann_points: float, price_per_point: float
    ) -> float:
        """江恩点数换算为价格

        Args:
            gann_points: 江恩点数
            price_per_point: 每个江恩点对应的价格

        Returns:
            价格距离
        """
        return gann_points * price_per_point

    def calculate_entry_distance(self, price_per_point: float) -> float:
        """计算入场间距（1个江恩点的价格距离）

        Args:
            price_per_point: 每个江恩点对应的价格

        Returns:
            入场间距价格
        """
        return self.gann_points_to_price(1, price_per_point)

    def calculate_pyramid_distance(self, price_per_point: float) -> float:
        """计算金字塔加仓间距（5个江恩点）

        Args:
            price_per_point: 每个江恩点对应的价格

        Returns:
            加仓间距价格
        """
        return self.gann_points_to_price(
            RISK_CONSTANTS.PYRAMID_DISTANCE_POINTS, price_per_point
        )

    def calculate_gap_threshold(self, price_per_point: float) -> float:
        """计算跳空否决阈值（1个江恩点）

        Args:
            price_per_point: 每个江恩点对应的价格

        Returns:
            跳空否决阈值价格
        """
        return self.gann_points_to_price(
            RISK_CONSTANTS.GAP_THRESHOLD_POINTS, price_per_point
        )

    def calculate_stop_loss_distance(
        self, n_value: float, price_per_point: float
    ) -> float:
        """计算止损距离（1个江恩点）

        Args:
            n_value: N值金额
            price_per_point: 每个江恩点对应的价格

        Returns:
            止损距离价格
        """
        return self.calculate_entry_distance(price_per_point)

    def get_gann_points_per_n_value(self) -> int:
        """获取N值对应的江恩点数"""
        return RISK_CONSTANTS.GANN_POINTS_PER_N_VALUE

    def get_pyramid_distance_points(self) -> int:
        """获取金字塔加仓间距（江恩点数）"""
        return RISK_CONSTANTS.PYRAMID_DISTANCE_POINTS

    def get_gap_threshold_points(self) -> int:
        """获取跳空否决阈值（江恩点数）"""
        return RISK_CONSTANTS.GAP_THRESHOLD_POINTS

    def validate_gann_point_config(self, config: GannPointConfig) -> bool:
        """验证江恩点配置"""
        if config.tick_size <= 0:
            logger.warning(f"品种{config.symbol}的Tick Size无效: {config.tick_size}")
            return False
        if config.price_per_gann_point <= 0:
            logger.warning(
                f"品种{config.symbol}的江恩点价格无效: {config.price_per_gann_point}"
            )
            return False
        return True
