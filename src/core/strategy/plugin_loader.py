#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugin_loader.py

"""
策略插件加载器 - 懒加载

设计原则（核心）：
1. 首次调用时才会扫描策略目录加载策略
2. 启动时不加载任何策略插件
3. 支持重新加载插件

策略目录：由 STRATEGY_PLUGIN_DIR 配置指定（默认 src/strategies）

懒加载机制：
- _loaded: 标记是否已加载
- load_plugins(): 首次调用时扫描目录
- 使用 importlib 动态加载 .py 文件
"""

import importlib.util
from pathlib import Path
from typing import Dict, Type, Optional
from src.core.strategy.base_strategy import BaseStrategy
from src.core.utils.logger import logger


class PluginLoader:
    """策略插件加载器（懒加载）"""

    _instance = None
    _loaded = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if PluginLoader._loaded:
            return
        self._plugins: Dict[str, Type[BaseStrategy]] = {}
        self._plugin_dir: Optional[str] = None
        # 不在 __init__ 中加载，等待首次调用 load_plugins()

    def load_plugins(self, plugin_dir: str = None) -> Dict[str, Type[BaseStrategy]]:
        """
        加载策略插件（懒加载）

        首次调用时才会扫描目录加载策略。

        Args:
            plugin_dir: 插件目录路径

        Returns:
            策略类字典 {STRATEGY_ID: StrategyClass}
        """
        if PluginLoader._loaded:
            return self._plugins

        if plugin_dir is None:
            from src.config.settings import settings
            plugin_dir = settings.STRATEGY_PLUGIN_DIR

        self._plugin_dir = plugin_dir
        plugin_path = Path(plugin_dir)

        if not plugin_path.exists():
            logger.warning(f"策略插件目录不存在: {plugin_dir}")
            PluginLoader._loaded = True
            return self._plugins

        logger.info(f"开始加载策略插件: {plugin_dir}")

        for py_file in plugin_path.glob("*.py"):
            if py_file.name.startswith("_"):
                continue

            try:
                spec = importlib.util.spec_from_file_location(
                    f"src.strategies.{py_file.stem}",
                    py_file
                )
                if spec is None or spec.loader is None:
                    continue

                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                for name, obj in module.__dict__.items():
                    if (isinstance(obj, type) and
                        issubclass(obj, BaseStrategy) and
                        obj is not BaseStrategy and
                        hasattr(obj, 'STRATEGY_ID')):
                        strategy_id = getattr(obj, 'STRATEGY_ID')
                        if strategy_id:
                            self._plugins[strategy_id] = obj
                            logger.info(f"加载策略插件: {strategy_id} ({obj.STRATEGY_NAME})")

            except Exception as e:
                logger.error(f"加载策略插件失败 {py_file.name}: {e}")

        # 加载自定义策略目录
        custom_dir = plugin_path / "custom"
        if custom_dir.exists():
            for py_file in custom_dir.glob("*.py"):
                if py_file.name.startswith("_"):
                    continue
                try:
                    spec = importlib.util.spec_from_file_location(
                        f"src.strategies.custom.{py_file.stem}",
                        py_file
                    )
                    if spec is None or spec.loader is None:
                        continue
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    for name, obj in module.__dict__.items():
                        if (isinstance(obj, type) and
                            issubclass(obj, BaseStrategy) and
                            obj is not BaseStrategy and
                            hasattr(obj, 'STRATEGY_ID')):
                            strategy_id = getattr(obj, 'STRATEGY_ID')
                            if strategy_id:
                                self._plugins[strategy_id] = obj
                                logger.info(f"加载自定义策略: {strategy_id} ({obj.STRATEGY_NAME})")
                except Exception as e:
                    logger.error(f"加载自定义策略失败 {py_file.name}: {e}")

        PluginLoader._loaded = True
        logger.info(f"策略插件加载完成: {len(self._plugins)} 个")
        return self._plugins

    def get_strategy_class(self, strategy_id: str) -> Optional[Type[BaseStrategy]]:
        """获取策略类（如果未加载则自动加载）"""
        if not PluginLoader._loaded:
            self.load_plugins()
        return self._plugins.get(strategy_id)

    def list_plugins(self) -> list:
        """列出所有已加载的插件"""
        if not PluginLoader._loaded:
            self.load_plugins()
        return [
            {
                'id': sid,
                'name': cls.STRATEGY_NAME,
                'version': getattr(cls, 'STRATEGY_VERSION', '1.0'),
                'author': getattr(cls, 'STRATEGY_AUTHOR', ''),
            }
            for sid, cls in self._plugins.items()
        ]

    def reload(self, plugin_dir: str = None):
        """重新加载所有插件"""
        self._plugins.clear()
        PluginLoader._loaded = False
        self.load_plugins(plugin_dir)


# 全局单例
plugin_loader = PluginLoader()