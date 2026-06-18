#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugin_manager.py

from typing import Dict, List, Optional, Type
from src.core.strategy.base_strategy import BaseStrategy
from src.core.strategy.plugin_loader import PluginLoader
from src.core.utils.logger import logger


class PluginManager:
    """策略插件管理器"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self._plugins: Dict[str, Type[BaseStrategy]] = {}
        self._instances: Dict[str, BaseStrategy] = {}
        self._loader = PluginLoader()
        self._loaded = False

    def load_plugins(self, plugin_dir: str = None) -> None:
        """加载所有策略插件"""
        if self._loaded:
            logger.info("策略插件已加载，跳过")
            return

        self._plugins = self._loader.load_plugins(plugin_dir)
        self._loaded = True
        logger.info(f"加载策略插件: {len(self._plugins)} 个")

    def get_strategy_class(self, strategy_id: str) -> Optional[Type[BaseStrategy]]:
        """获取策略类"""
        return self._plugins.get(strategy_id)

    def get_strategy(self, strategy_id: str, config: Dict = None) -> Optional[BaseStrategy]:
        """获取策略实例（单例）"""
        if strategy_id not in self._plugins:
            logger.warning(f"策略插件不存在: {strategy_id}")
            return None

        if strategy_id not in self._instances:
            strategy_class = self._plugins[strategy_id]
            self._instances[strategy_id] = strategy_class(config or {})
            self._instances[strategy_id].init()

        return self._instances[strategy_id]

    def create_strategy(self, strategy_id: str, config: Dict = None) -> Optional[BaseStrategy]:
        """创建新的策略实例（非单例）"""
        if strategy_id not in self._plugins:
            logger.warning(f"策略插件不存在: {strategy_id}")
            return None

        strategy_class = self._plugins[strategy_id]
        instance = strategy_class(config or {})
        instance.init()
        return instance

    def list_plugins(self) -> List[Dict]:
        """列出所有插件"""
        return self._loader.list_plugins()

    def reload(self, plugin_dir: str = None) -> None:
        """重新加载插件"""
        self._plugins.clear()
        self._instances.clear()
        self._loaded = False
        self.load_plugins(plugin_dir)
        logger.info("策略插件已重新加载")