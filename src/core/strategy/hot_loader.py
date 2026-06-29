#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/hot_loader.py

"""
策略热部署加载器

功能：
1. 将数据库中代码部署到文件系统
2. 触发 PluginLoader 重新加载
3. 支持卸载自定义策略

设计原则：
- 自定义策略存放在 src/strategies/custom/ 目录
- 每个策略独立文件
- 支持热加载（无需重启服务）
"""

import sys
from pathlib import Path
from typing import Optional
from src.core.strategy.plugin_loader import plugin_loader
from src.core.utils.logger import logger


class HotStrategyLoader:
    """策略热部署加载器"""

    CUSTOM_DIR = Path("src/strategies/custom")

    @classmethod
    def ensure_custom_dir(cls):
        """确保自定义策略目录存在"""
        cls.CUSTOM_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def deploy(cls, strategy_id: str, code: str, user_id: Optional[str] = None) -> dict:
        """
        将策略部署到运行时环境（热加载）

        Args:
            strategy_id: 策略ID
            code: 策略源码
            user_id: 用户ID（用于隔离）

        Returns:
            部署结果
        """
        cls.ensure_custom_dir()

        # 使用 user_id 隔离
        if user_id:
            strategy_dir = cls.CUSTOM_DIR / str(user_id)
            strategy_dir.mkdir(parents=True, exist_ok=True)
            file_path = strategy_dir / f"{strategy_id}.py"
        else:
            file_path = cls.CUSTOM_DIR / f"{strategy_id}.py"

        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(code)

        # 清除旧模块缓存
        module_name = f"src.strategies.custom.{strategy_id}"
        if user_id:
            module_name = f"src.strategies.custom.{user_id}.{strategy_id}"

        if module_name in sys.modules:
            del sys.modules[module_name]

        # 重新加载插件
        plugin_loader.reload()

        logger.info(f"策略已热部署: {strategy_id}, file={file_path}")
        return {"status": "deployed", "file": str(file_path)}

    @classmethod
    def undeploy(cls, strategy_id: str, user_id: Optional[str] = None) -> dict:
        """
        从运行时环境卸载策略

        Args:
            strategy_id: 策略ID
            user_id: 用户ID（用于隔离）

        Returns:
            卸载结果
        """
        # 查找并删除文件
        if user_id:
            strategy_dir = cls.CUSTOM_DIR / str(user_id)
            file_path = strategy_dir / f"{strategy_id}.py"
        else:
            file_path = cls.CUSTOM_DIR / f"{strategy_id}.py"

        if file_path.exists():
            file_path.unlink()
            logger.info(f"策略文件已删除: {file_path}")

        # 清除模块缓存
        module_name = f"src.strategies.custom.{strategy_id}"
        if user_id:
            module_name = f"src.strategies.custom.{user_id}.{strategy_id}"

        if module_name in sys.modules:
            del sys.modules[module_name]

        # 重新加载插件
        plugin_loader.reload()

        return {"status": "undeployed"}

    @classmethod
    def get_deployed_strategies(cls, user_id: Optional[str] = None) -> list:
        """获取已部署的策略列表"""
        cls.ensure_custom_dir()

        if user_id:
            strategy_dir = cls.CUSTOM_DIR / str(user_id)
        else:
            strategy_dir = cls.CUSTOM_DIR

        if not strategy_dir.exists():
            return []

        return [f.stem for f in strategy_dir.glob("*.py") if not f.name.startswith("_")]