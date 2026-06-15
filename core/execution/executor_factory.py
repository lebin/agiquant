#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


from typing import Dict, Optional
from core.config.config_center import ConfigCenter
from core.execution.base_executor import BaseExecutor
from core.utils.logger import logger

class ExecutorFactory:
    """交易执行器工厂"""
    
    def __init__(self):
        self.config = ConfigCenter()
        self._executors = {}
        self._executor_classes = {}
        
    def register_executor(self, name: str, executor_class):
        """注册交易执行器类"""
        self._executor_classes[name] = executor_class
        logger.info(f"交易执行器已注册: {name}")
        
    def get_executor(self, symbol: str) -> BaseExecutor:
        """获取交易执行器实例"""
        source_name = self.config.get_trading_source(symbol)
        return self._get_executor(source_name, symbol)
        
    def _get_executor(self, source_name: str, symbol: Optional[str] = None) -> BaseExecutor:
        if source_name not in self._executors:
            if source_name not in self._executor_classes:
                raise ValueError(f"交易执行器未注册: {source_name}")
            self._executors[source_name] = self._executor_classes[source_name]()
        return self._executors[source_name]