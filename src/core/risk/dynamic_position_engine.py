#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/dynamic_position_engine.py

"""
动态仓位计算引擎

基于《自进化分仓风控交易系统》白皮书V9.5。

仓位计算公式：
仓位 = N值 / (止损距离 × 合约乘数) × VI调整因子

精度要求：精确到6位小数
"""

import pandas as pd
from typing import Optional

from src.core.risk.n_value_engine import NValueEngine
from src.core.risk.gann_point_calculator import GannPointCalculator
from src.core.risk.volatility_calculator import VolatilityAdaptiveCalculator
from src.core.risk.tick_size_manager import TickSizeManager
from src.core.risk.risk_constants import RISK_CONSTANTS
from src.core.utils.logger import logger


class DynamicPositionEngine:
    """动态仓位计算引擎

    仓位计算公式（V9.5）：
    仓位 = N值 / (止损距离 × 合约乘数) × VI调整因子

    精度：精确到6位小数

    使用示例：
        engine = DynamicPositionEngine()
        position = engine.calculate_position(
            plan_equity=1_000_000,
            symbol='jm2609',
            entry_price=1280.0,
            direction='long',
            contract_multiplier=60,
            prices_history=df,
        )
        # position = 2.5 手
    """

    def __init__(
        self,
        n_value_engine: Optional[NValueEngine] = None,
        gann_calculator: Optional[GannPointCalculator] = None,
        vi_calculator: Optional[VolatilityAdaptiveCalculator] = None,
        tick_manager: Optional[TickSizeManager] = None,
    ):
        self.n_value_engine = n_value_engine or NValueEngine()
        self.gann_calculator = gann_calculator or GannPointCalculator()
        self.vi_calculator = vi_calculator or VolatilityAdaptiveCalculator()
        self.tick_manager = tick_manager or TickSizeManager()

    def calculate_position(
        self,
        plan_equity: float,
        symbol: str,
        entry_price: float,
        direction: str,
        contract_multiplier: float,
        prices_history: Optional[pd.DataFrame] = None,
        stop_loss_price: Optional[float] = None,
    ) -> float:
        """计算精确仓位（6位小数精度）

        Args:
            plan_equity: 计划总权益
            symbol: 品种代码
            entry_price: 入场价格
            direction: 'long' 或 'short'
            contract_multiplier: 合约乘数
            prices_history: 历史价格数据（用于VI计算）
            stop_loss_price: 指定止损价（可选，否则自动计算）

        Returns:
            建议仓位数量（手数，6位小数）
        """
        # 1. 计算N值
        n_value = self.n_value_engine.calculate_n_value(plan_equity)
        if n_value <= 0:
            return 0.0

        # 2. 获取Tick Size
        tick = self.tick_manager.get_tick_size(symbol)

        # 3. 计算止损距离
        if stop_loss_price is not None:
            stop_distance = abs(entry_price - stop_loss_price)
        else:
            # 默认止损距离 = 1个江恩点
            price_per_point = tick * 10
            stop_distance = self.gann_calculator.calculate_entry_distance(price_per_point)

        if stop_distance <= 0:
            logger.warning(f"止损距离为0，无法计算仓位: {symbol}")
            return 0.0

        # 4. 计算VI调整因子
        vi_factor = 1.0
        if prices_history is not None and len(prices_history) > 0:
            vi = self.vi_calculator.calculate_vi(prices_history)
            vi_factor = self.vi_calculator.calculate_position_factor(vi)
            logger.debug(f"VI={vi:.4f}, 因子={vi_factor:.4f}")

        # 5. 精确仓位计算（6位小数）
        position = n_value / (stop_distance * contract_multiplier) * vi_factor
        position = round(position, RISK_CONSTANTS.POSITION_SCALE)

        logger.debug(
            f"仓位计算: N值={n_value:.2f}, 止损距离={stop_distance:.2f}, "
            f"合约乘数={contract_multiplier}, VI因子={vi_factor:.4f}, "
            f"仓位={position:.6f}"
        )

        return max(position, 0)

    def calculate_with_stop_loss(
        self,
        plan_equity: float,
        symbol: str,
        entry_price: float,
        direction: str,
        contract_multiplier: float,
        stop_loss_price: float,
        prices_history: Optional[pd.DataFrame] = None,
    ) -> float:
        """使用指定止损价计算仓位

        Args:
            plan_equity: 计划总权益
            symbol: 品种代码
            entry_price: 入场价格
            direction: 'long' 或 'short'
            contract_multiplier: 合约乘数
            stop_loss_price: 止损价格
            prices_history: 历史价格数据

        Returns:
            建议仓位数量
        """
        return self.calculate_position(
            plan_equity=plan_equity,
            symbol=symbol,
            entry_price=entry_price,
            direction=direction,
            contract_multiplier=contract_multiplier,
            prices_history=prices_history,
            stop_loss_price=stop_loss_price,
        )
