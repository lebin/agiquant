#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/tick_size_manager.py

"""
Tick Size 合规管理

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
- 止损价必须根据Tick Size合规取整
- 向不利于持仓方向取整（多头止损向下取整，空头止损向上取整）
- 从 futures_config.csv 动态加载Tick Size配置
"""

import math
import re
from typing import Dict, Optional

from src.core.utils.logger import logger


class TickSizeManager:
    """Tick Size 合规管理

    核心职责：
    1. 从配置文件获取品种的Tick Size
    2. 对止损价进行合规取整
    3. 验证价格是否符合Tick Size

    使用示例：
        manager = TickSizeManager()
        # 多头止损：向下取整
        stop = manager.round_stop_loss(1278.5, 'long', 'jm2609')
        # stop = 1278.0 (假设jm的tick=0.5)

        # 空头止损：向上取整
        stop = manager.round_stop_loss(1278.3, 'short', 'jm2609')
        # stop = 1278.5
    """

    def __init__(self):
        self._tick_size_cache: Dict[str, float] = {}
        self._load_from_config()

    def _load_from_config(self):
        """从 future_config.csv 加载Tick Size配置"""
        try:
            import csv
            from pathlib import Path
            from src.config.settings import settings

            config_path = Path(settings.DATA_ROOT).expanduser() / "base" / "future_config.csv"
            if not config_path.exists():
                logger.warning(f"期货配置文件不存在: {config_path}")
                return

            with open(config_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = (row.get('code') or row.get('品种代码') or '').strip().upper()
                    tick_str = (row.get('tick_size') or row.get('最小变动价格') or '').strip()
                    if code and tick_str:
                        try:
                            tick = float(tick_str.replace(',', ''))
                            if tick > 0:
                                self._tick_size_cache[code] = tick
                        except (ValueError, TypeError):
                            pass

            logger.info(f"从CSV加载Tick Size: {len(self._tick_size_cache)} 个品种")
        except Exception as e:
            logger.warning(f"加载Tick Size配置失败: {e}")

    def get_tick_size(self, symbol: str) -> float:
        """获取品种的Tick Size

        Args:
            symbol: 品种代码（如 "jm2609", "JM2609", "rb2610"）

        Returns:
            Tick Size（最小变动价位）
        """
        # 提取品种前缀（去除数字部分）
        prefix = re.sub(r'\d+', '', symbol).upper()

        if prefix in self._tick_size_cache:
            return self._tick_size_cache[prefix]

        # 尝试小写
        prefix_lower = prefix.lower()
        if prefix_lower in self._tick_size_cache:
            return self._tick_size_cache[prefix_lower]

        # 默认值
        logger.debug(f"品种{symbol}未找到Tick Size配置，使用默认值0.01")
        return 0.01

    def round_stop_loss(
        self, stop_price: float, direction: str, symbol: str
    ) -> float:
        """止损价合规取整

        核心规则：
        - 多头止损：向下取整（保护性，给更多空间）
        - 空头止损：向上取整（保护性，给更多空间）

        Args:
            stop_price: 计算出的止损价
            direction: 'long' 或 'short'
            symbol: 品种代码

        Returns:
            合规取整后的止损价
        """
        tick = self.get_tick_size(symbol)

        if tick <= 0:
            return stop_price

        if direction == 'long':
            # 多头止损：向下取整（保护性）
            return math.floor(stop_price / tick) * tick
        elif direction == 'short':
            # 空头止损：向上取整（保护性）
            return math.ceil(stop_price / tick) * tick
        else:
            return stop_price

    def round_price(self, price: float, symbol: str) -> float:
        """价格合规取整（最近的Tick）

        Args:
            price: 原始价格
            symbol: 品种代码

        Returns:
            合规取整后的价格
        """
        tick = self.get_tick_size(symbol)
        if tick <= 0:
            return price
        return round(price / tick) * tick

    def is_valid_price(self, price: float, symbol: str) -> bool:
        """验证价格是否符合Tick Size

        Args:
            price: 待验证价格
            symbol: 品种代码

        Returns:
            是否合法
        """
        tick = self.get_tick_size(symbol)
        if tick <= 0:
            return True
        remainder = price % tick
        return abs(remainder) < 1e-10 or abs(remainder - tick) < 1e-10

    def get_tick_size_map(self) -> Dict[str, float]:
        """获取完整的Tick Size映射表"""
        return dict(self._tick_size_cache)
