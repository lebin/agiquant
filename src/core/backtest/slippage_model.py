#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
动态滑点模型
"""

import numpy as np
from typing import Dict, Optional
from core.config.futures_config_manager import FuturesConfigManager

class DynamicSlippageModel:
    """动态滑点模型"""
    
    def __init__(self):
        self.futures_manager = FuturesConfigManager()
        self.base_slippage = {
            'rb': 1.0, 'hc': 1.0, 'ag': 1.0, 'au': 0.5,
            'm': 1.0, 'y': 2.0, 'i': 0.5, 'c': 1.0,
            'TA': 2.0, 'MA': 1.0, 'SA': 1.0,
            'IF': 0.2, 'IC': 0.2,
            'default': 0.5
        }
        
    def _extract_base_code(self, symbol: str) -> str:
        code = symbol.split('.')[0]
        import re
        return re.sub(r'\d+', '', code)
        
    def calculate_slippage(self, symbol: str, order_volume: float,
                          market_volume: float = None, volatility: float = None) -> float:
        """计算动态滑点"""
        base_code = self._extract_base_code(symbol)
        base = self.base_slippage.get(base_code, self.base_slippage['default'])
        config = self.futures_manager.get_config(symbol)
        price_tick = config.get('price_tick', 1.0)
        
        volume_factor = 1.0
        if market_volume is not None and market_volume > 0:
            volume_ratio = min(order_volume / market_volume, 0.5)
            volume_factor = 1.0 + volume_ratio * 3.0
            
        volatility_factor = 1.0
        if volatility is not None:
            volatility_factor = 1.0 + min(volatility * 10, 2.0)
            
        slippage_points = base * volume_factor * volatility_factor
        slippage_price = max(slippage_points * price_tick, price_tick)
        return slippage_price