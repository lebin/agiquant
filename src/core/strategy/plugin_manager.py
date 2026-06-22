#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugin_manager.py

"""
策略插件管理器 - 懒加载

功能：
1. 获取策略插件类
2. 创建策略实例（单例/新实例）
3. 列出所有已加载的插件

设计原则：
- 策略实例缓存（单例模式）
- 支持创建新的独立实例
"""

from typing import Dict, Optional, Type
from src.core.strategy.base_strategy import BaseStrategy
from src.core.strategy.plugin_loader import plugin_loader
from src.core.utils.logger import logger


class PluginManager:
    """策略插件管理器（懒加载）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        self._instances: Dict[str, BaseStrategy] = {}

    def _ensure_loaded(self):
        """确保插件已加载"""
        if not hasattr(plugin_loader, '_loaded') or not plugin_loader._loaded:
            plugin_loader.load_plugins()

    def get_strategy_class(self, strategy_id: str) -> Optional[Type[BaseStrategy]]:
        """获取策略类"""
        self._ensure_loaded()
        return plugin_loader.get_strategy_class(strategy_id)

    def get_strategy(self, strategy_id: str, config: Dict = None) -> Optional[BaseStrategy]:
        """
        获取策略实例（单例）

        如果策略尚未实例化，则创建并缓存。

        Args:
            strategy_id: 策略ID
            config: 策略配置

        Returns:
            策略实例
        """
        self._ensure_loaded()

        if strategy_id not in plugin_loader._plugins:
            logger.warning(f"策略插件不存在: {strategy_id}")
            return None

        if strategy_id not in self._instances:
            strategy_class = plugin_loader._plugins[strategy_id]
            self._instances[strategy_id] = strategy_class(config or {})
            self._instances[strategy_id].init()
            logger.info(f"策略实例已创建: {strategy_id}")

        return self._instances[strategy_id]

    def create_strategy(self, strategy_id: str, config: Dict = None) -> Optional[BaseStrategy]:
        """
        创建新的策略实例（非单例）

        每次调用都会创建新实例。

        Args:
            strategy_id: 策略ID
            config: 策略配置

        Returns:
            新的策略实例
        """
        self._ensure_loaded()

        if strategy_id not in plugin_loader._plugins:
            logger.warning(f"策略插件不存在: {strategy_id}")
            return None

        strategy_class = plugin_loader._plugins[strategy_id]
        instance = strategy_class(config or {})
        instance.init()
        return instance

    def list_plugins(self) -> list:
        """列出所有已加载的插件"""
        self._ensure_loaded()
        return plugin_loader.list_plugins()

    def reload(self, plugin_dir: str = None):
        """重新加载所有插件"""
        self._instances.clear()
        plugin_loader.reload(plugin_dir)


# 全局单例
plugin_manager = PluginManager()