#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


from typing import Dict, List, Optional
import yaml
from pathlib import Path
from core.strategy.auto_trader import AutoTrader
from core.utils.logger import logger

class StrategyManager:
    """多策略管理器"""
    
    def __init__(self, config_file: str = "config/strategies.yaml"):
        self.config_file = Path(config_file)
        self.strategies = {}
        self._load_strategies()
        
    def _load_strategies(self):
        """加载策略配置"""
        if not self.config_file.exists():
            logger.warning(f"策略配置文件不存在: {self.config_file}")
            return
            
        with open(self.config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            
        for strategy_id, strategy_config in config.get('strategies', {}).items():
            if strategy_config.get('enabled', False):
                self.strategies[strategy_id] = AutoTrader(strategy_config)
                logger.info(f"策略加载: {strategy_id}")
                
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