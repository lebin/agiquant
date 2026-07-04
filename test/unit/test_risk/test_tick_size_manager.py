#!/usr/bin/env python3
"""Tick Size管理器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.tick_size_manager import TickSizeManager


class TestTickSizeManager:
    """Tick Size管理器测试"""

    def setup_method(self):
        self.manager = TickSizeManager()

    def test_get_tick_size(self):
        """测试获取Tick Size"""
        # 应该返回配置中的值或默认值
        tick = self.manager.get_tick_size("jm2609")
        assert tick > 0

    def test_round_stop_loss_long(self):
        """测试多头止损向下取整"""
        # 多头止损：向下取整
        stop = self.manager.round_stop_loss(1278.7, 'long', 'jm2609')
        tick = self.manager.get_tick_size('jm2609')
        expected = int(1278.7 / tick) * tick
        assert stop == expected

    def test_round_stop_loss_short(self):
        """测试空头止损向上取整"""
        # 空头止损：向上取整
        stop = self.manager.round_stop_loss(1278.3, 'short', 'jm2609')
        tick = self.manager.get_tick_size('jm2609')
        import math
        expected = math.ceil(1278.3 / tick) * tick
        assert stop == expected

    def test_round_price(self):
        """测试价格合规取整"""
        price = self.manager.round_price(1278.7, 'jm2609')
        tick = self.manager.get_tick_size('jm2609')
        expected = round(1278.7 / tick) * tick
        assert price == expected

    def test_is_valid_price(self):
        """测试价格验证"""
        tick = self.manager.get_tick_size('jm2609')
        valid_price = round(1278.7 / tick) * tick
        assert self.manager.is_valid_price(valid_price, 'jm2609') is True

    def test_default_tick_size(self):
        """测试未知品种使用默认Tick Size"""
        tick = self.manager.get_tick_size("UNKNOWN_CODE_123")
        assert tick == 0.01  # 默认值

    def test_tick_size_map(self):
        """测试获取完整映射表"""
        tick_map = self.manager.get_tick_size_map()
        assert isinstance(tick_map, dict)
        assert len(tick_map) > 0
