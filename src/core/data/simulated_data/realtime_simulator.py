#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/simulated_data/realtime_simulator.py

"""
实时行情仿真器 - 完全自包含，无外部依赖

功能：
1. 基于最后交易日数据生成仿真实时行情
2. 使用 Ornstein-Uhlenbeck 过程模拟价格波动
3. 不依赖任何外部API（不再从腾讯/新浪获取）

设计原则：
- 不依赖任何第三方数据源 SDK
- 完全自包含，无网络请求
- 价格围绕前收盘价随机漫步
- 动态生成买卖盘口数据
"""

import random
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Optional
from src.core.utils.logger import logger


class RealtimeSimulator:
    """实时行情仿真器 - 完全自包含，无外部依赖"""

    def __init__(self):
        """初始化行情仿真器"""
        self._last_day_cache: Dict[str, Dict] = {}
        self._quote_cache: Dict[str, Dict] = {}
        self._rng = np.random.RandomState()
        self._init_time = datetime.now()

    def get_quote(self, symbol: str) -> Dict:
        """
        获取仿真实时行情

        流程：
        1. 获取最后交易日数据（收盘价/高低点）
        2. 使用OU过程生成日内价格路径
        3. 返回当前时刻的仿真行情

        Returns:
            行情数据字典
        """
        # 1. 获取基准价格
        base_data = self._get_last_trading_day(symbol)
        if base_data is None:
            # 无历史数据，使用随机基准
            base_price = 100 + random.random() * 900
            last_close = base_price
            last_high = base_price * 1.02
            last_low = base_price * 0.98
            last_open = base_price
        else:
            last_close = base_data.get('close', 100)
            last_high = base_data.get('high', last_close * 1.02)
            last_low = base_data.get('low', last_close * 0.98)
            last_open = base_data.get('open', last_close)

        # 2. 生成当前价格（OU过程）
        current_price = self._simulate_price(symbol, last_close, last_low, last_high)

        # 3. 构建实时行情
        return {
            'symbol': symbol,
            'last_price': round(current_price, 2),
            'bid_price': round(current_price * (1 - 0.001 * random.random()), 2),
            'ask_price': round(current_price * (1 + 0.001 * random.random()), 2),
            'bid_volume': random.randint(10, 100),
            'ask_volume': random.randint(10, 100),
            'open': round(last_open, 2),
            'high': round(max(last_high, current_price), 2),
            'low': round(min(last_low, current_price), 2),
            'close': round(last_close, 2),
            'prev_close': round(last_close, 2),
            'volume': random.randint(1000, 10000),
            'amount': round(current_price * random.randint(1000, 10000), 2),
            'change': round(current_price - last_close, 2),
            'change_pct': round((current_price - last_close) / last_close * 100, 2) if last_close != 0 else 0,
            'timestamp': datetime.now().isoformat(),
            'error': False
        }

    def _get_last_trading_day(self, symbol: str) -> Optional[Dict]:
        """获取最后一个交易日的数据"""
        if symbol in self._last_day_cache:
            return self._last_day_cache[symbol]

        try:
            from src.core.data.simulated_data.data_loader import BuiltinDataLoader
            loader = BuiltinDataLoader()
            df = loader.load_data(symbol, '1d')
            if not df.empty:
                last_row = df.iloc[-1]
                result = {
                    'open': float(last_row.get('open', 0)),
                    'high': float(last_row.get('high', 0)),
                    'low': float(last_row.get('low', 0)),
                    'close': float(last_row.get('close', 0)),
                    'volume': float(last_row.get('volume', 0))
                }
                self._last_day_cache[symbol] = result
                return result
        except Exception as e:
            logger.debug(f"获取最后交易日数据失败 {symbol}: {e}")

        return None

    def _simulate_price(self, symbol: str, mean_price: float, low: float, high: float) -> float:
        """
        使用OU过程模拟当前价格

        Args:
            symbol: 品种代码
            mean_price: 均值价格（前收盘价）
            low: 当日最低价
            high: 当日最高价

        Returns:
            模拟当前价格
        """
        if symbol not in self._quote_cache:
            self._quote_cache[symbol] = mean_price

        # OU过程参数
        dt = 1 / 252 / 60
        theta = 0.1
        sigma = 0.01

        current = self._quote_cache[symbol]
        drift = theta * (mean_price - current) * dt
        diffusion = sigma * current * np.sqrt(dt) * self._rng.normal(0, 1)
        new_price = current + drift + diffusion

        # 约束在当日高低点范围内
        new_price = max(new_price, low * 0.95)
        new_price = min(new_price, high * 1.05)

        self._quote_cache[symbol] = new_price
        return new_price

    def reset(self):
        """重置仿真器"""
        self._quote_cache.clear()
        self._init_time = datetime.now()
        logger.info("实时行情仿真器已重置")