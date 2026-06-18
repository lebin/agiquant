#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugin_loader.py

import importlib
import inspect
from pathlib import Path
from typing import Dict, List, Optional, Type
from src.core.strategy.base_strategy import BaseStrategy
from src.core.utils.logger import logger
from src.config.settings import settings


class PluginLoader:
    """策略插件加载器"""

    def __init__(self):
        self._plugin_dir = settings.STRATEGY_PLUGIN_DIR

    def load_plugins(self, plugin_dir: str = None) -> Dict[str, Type[BaseStrategy]]:
        """加载策略插件"""
        plugin_dir = plugin_dir or self._plugin_dir
        plugins = {}

        plugin_path = Path(plugin_dir)
        if not plugin_path.exists():
            logger.warning(f"策略插件目录不存在: {plugin_dir}")
            return plugins

        # 遍历插件目录下的所有 Python 文件
        for py_file in plugin_path.glob("*.py"):
            if py_file.name.startswith("_"):
                continue

            module_name = py_file.stem
            try:
                # 动态导入模块
                spec = importlib.util.spec_from_file_location(
                    f"src.core.strategy.plugins.{module_name}",
                    py_file
                )
                if spec is None or spec.loader is None:
                    continue

                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                # 查找策略类
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if (issubclass(obj, BaseStrategy) and
                        obj is not BaseStrategy and
                        hasattr(obj, 'STRATEGY_ID')):
                        strategy_id = getattr(obj, 'STRATEGY_ID')
                        if strategy_id:
                            plugins[strategy_id] = obj
                            logger.info(f"加载策略插件: {strategy_id} ({obj.STRATEGY_NAME})")

            except Exception as e:
                logger.error(f"加载策略插件失败 {py_file.name}: {e}")

        return plugins

    def list_plugins(self) -> List[Dict]:
        """列出所有可用的策略插件信息"""
        plugins = self.load_plugins()
        result = []
        for strategy_id, strategy_class in plugins.items():
            result.append({
                'id': strategy_id,
                'name': getattr(strategy_class, 'STRATEGY_NAME', '未知'),
                'version': getattr(strategy_class, 'STRATEGY_VERSION', '1.0'),
                'author': getattr(strategy_class, 'STRATEGY_AUTHOR', ''),
            })
        return result