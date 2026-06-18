#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/strategy_params.py

from typing import Dict, Optional
import yaml
from pathlib import Path
from src.core.utils.logger import logger


class StrategyParamManager:
    """策略参数管理器"""

    def __init__(self, config_file: str = "src/config/strategies.yaml"):
        self.config_file = Path(config_file)
        self._config = self._load_config()

    def _load_config(self) -> Dict:
        """加载配置"""
        if not self.config_file.exists():
            return {'strategies': {}}
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception:
            return {'strategies': {}}

    def _save_config(self):
        """保存配置"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self._config, f, default_flow_style=False)

    def get_params(self, strategy_id: str, mode: str = 'sim') -> Dict:
        """获取策略参数"""
        strategy = self._config.get('strategies', {}).get(strategy_id, {})
        if mode == 'sim':
            return strategy.get('sim_params', {})
        else:
            return strategy.get('real_params', {})

    def update_params(self, strategy_id: str, mode: str, params: Dict) -> bool:
        """更新策略参数"""
        if strategy_id not in self._config.get('strategies', {}):
            return False
        self._config['strategies'][strategy_id][f'{mode}_params'] = params
        self._save_config()
        logger.info(f"策略参数已更新: {strategy_id} ({mode})")
        return True

    def switch_mode(self, strategy_id: str, mode: str) -> bool:
        """切换策略模式"""
        if strategy_id not in self._config.get('strategies', {}):
            return False
        self._config['strategies'][strategy_id]['mode'] = mode
        self._save_config()
        logger.info(f"策略模式已切换: {strategy_id} -> {mode}")
        return True