#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/executor_factory.py

from typing import Dict, Optional
from src.config.config_center import ConfigCenter
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger


class ExecutorFactory:
    """交易执行器工厂"""

    def __init__(self):
        self.config = ConfigCenter()
        self._executors: Dict[str, BaseExecutor] = {}
        self._executor_classes: Dict[str, type] = {}

    def register_executor(self, name: str, executor_class: type):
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
            try:
                self._executors[source_name] = self._executor_classes[source_name]()
            except Exception as e:
                logger.error(f"创建执行器失败 {source_name}: {e}")
                raise
        return self._executors[source_name]