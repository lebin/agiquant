#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/strategy_manager.py

"""
多策略管理器（V9.5版）

功能：
1. 加载策略配置
2. 管理多个策略实例
3. 启动/停止所有策略
4. 支持 ExecutionMode 传递

设计原则：
- 从 YAML 配置文件加载策略配置
- 支持策略的动态启用/禁用
- 向后兼容旧版构造函数
"""

from typing import Dict, List, Optional
import yaml
from pathlib import Path
from src.core.strategy.auto_trader import AutoTrader
from src.core.strategy.signal_router import ExecutionMode
from src.core.utils.logger import logger


class StrategyManager:
    """多策略管理器"""

    def __init__(self, config_file: str = "src/config/strategies.yaml",
                 mode: str = ExecutionMode.LIVE_MANUAL,
                 plan_manager=None):
        """
        初始化策略管理器

        Args:
            config_file: 策略配置文件路径
            mode: 执行模式
            plan_manager: 计划管理器（可选）
        """
        self.config_file = Path(config_file)
        self.mode = mode
        self.plan_manager = plan_manager
        self.strategies: Dict[str, AutoTrader] = {}
        self._load_strategies()

    def _load_strategies(self):
        """加载策略配置"""
        if not self.config_file.exists():
            logger.warning(f"策略配置文件不存在: {self.config_file}")
            return

        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            for strategy_id, strategy_config in config.get('strategies', {}).items():
                if strategy_config.get('enabled', False):
                    self.strategies[strategy_id] = AutoTrader(
                        strategy_config,
                        mode=self.mode,
                        plan_manager=self.plan_manager,
                    )
                    logger.info(f"策略加载: {strategy_id}")

        except Exception as e:
            logger.error(f"加载策略配置失败: {e}")

    def get_strategy(self, strategy_id: str) -> Optional[AutoTrader]:
        """获取策略实例"""
        return self.strategies.get(strategy_id)

    def start_all(self):
        """启动所有策略"""
        for strategy_id, strategy in self.strategies.items():
            strategy.start()
            logger.info(f"策略启动: {strategy_id}")

    def stop_all(self):
        """停止所有策略"""
        for strategy_id, strategy in self.strategies.items():
            strategy.stop()
            logger.info(f"策略停止: {strategy_id}")

    def get_all_status(self) -> Dict:
        """获取所有策略状态"""
        return {sid: s.get_status() for sid, s in self.strategies.items()}
