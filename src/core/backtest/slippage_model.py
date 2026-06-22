#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/backtest/slippage_model.py

"""
动态滑点模型

功能：
1. 计算动态滑点（基于成交量、波动率）
2. 支持不同品种的滑点配置

设计原则：
- 滑点与市场流动性相关
- 大单交易滑点更大
- 高波动时滑点更大
"""

import re
from typing import Optional
from src.config.futures_config_manager import FuturesConfigManager


class DynamicSlippageModel:
    """动态滑点模型"""

    def __init__(self):
        """初始化动态滑点模型"""
        self.futures_manager = FuturesConfigManager()

        # 基础滑点配置（按品种）
        self.base_slippage = {
            'rb': 1.0, 'hc': 1.0, 'ag': 1.0, 'au': 0.5,
            'm': 1.0, 'y': 2.0, 'i': 0.5, 'c': 1.0,
            'TA': 2.0, 'MA': 1.0, 'SA': 1.0,
            'IF': 0.2, 'IC': 0.2, 'IH': 0.2,
            'sc': 2.0, 'lu': 1.0, 'nr': 1.0,
            'lc': 50.0, 'si': 5.0,
            'default': 0.5
        }

    def _extract_base_code(self, symbol: str) -> str:
        """提取品种基础代码"""
        code = symbol.split('.')[0]
        return re.sub(r'\d+', '', code)

    def calculate_slippage(self, symbol: str, order_volume: float,
                          market_volume: float = None, volatility: float = None) -> float:
        """
        计算动态滑点

        Args:
            symbol: 品种代码
            order_volume: 订单数量
            market_volume: 市场成交量
            volatility: 波动率

        Returns:
            滑点价格
        """
        base_code = self._extract_base_code(symbol)
        base = self.base_slippage.get(base_code, self.base_slippage['default'])

        config = self.futures_manager.get_config(symbol)
        price_tick = config.get('price_tick', 1.0) if config else 1.0

        # 成交量因子：订单量占市场成交量比例越大，滑点越大
        volume_factor = 1.0
        if market_volume is not None and market_volume > 0:
            volume_ratio = min(order_volume / market_volume, 0.5)
            volume_factor = 1.0 + volume_ratio * 3.0

        # 波动率因子：波动越大，滑点越大
        volatility_factor = 1.0
        if volatility is not None:
            volatility_factor = 1.0 + min(volatility * 10, 2.0)

        slippage_points = base * volume_factor * volatility_factor
        slippage_price = max(slippage_points * price_tick, price_tick)

        return slippage_price