#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/executor_factory.py

"""
交易执行器工厂 - 自动懒加载
首次调用时自动扫描并注册所有可用的交易执行器
"""

from typing import Dict, Optional, Type, List, Tuple
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger


class ExecutorFactory:
    """交易执行器工厂（自动懒加载）"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if ExecutorFactory._initialized:
            return
        ExecutorFactory._initialized = True

        self._executors: Dict[str, BaseExecutor] = {}
        self._executor_classes: Dict[str, Type] = {}
        self._executor_imports: List[Tuple[str, str, str]] = []

        # 配置所有可用的执行器（仅记录配置，不实际导入）
        self._configure_executors()

        logger.debug("执行器工厂初始化完成（懒加载模式）")

    def _configure_executors(self):
        """配置所有可用的执行器（仅记录导入路径，不实际导入）"""
        executors = [
            ('tqsdk', 'src.core.execution.tqsdk_executor', 'TqSdkExecutor'),
            ('ctp', 'src.core.execution.ctp_executor', 'CTPExecutor'),
            ('xtquant', 'src.core.execution.xtquant_executor', 'XtQuantExecutor'),
            ('myquant', 'src.core.execution.myquant_executor', 'MyQuantExecutor'),
            ('tiger', 'src.core.execution.tiger_executor', 'TigerExecutor'),
            ('futu', 'src.core.execution.futu_executor', 'FutuExecutor'),
            ('ib', 'src.core.execution.ib_executor', 'IBExecutor'),
            ('oes', 'src.core.execution.oes_executor', 'OESExecutor'),
        ]
        self._executor_imports = executors

    def _load_executor(self, name: str, module_path: str, class_name: str) -> bool:
        """
        动态加载执行器
        返回 True 表示加载成功，False 表示失败
        """
        try:
            module = __import__(module_path, fromlist=[class_name])
            executor_class = getattr(module, class_name)
            self._executor_classes[name] = executor_class
            logger.debug(f"交易执行器已加载: {name}")
            return True
        except ImportError as e:
            logger.debug(f"交易执行器 {name} 不可用（缺少依赖: {e}）")
            return False
        except Exception as e:
            logger.warning(f"交易执行器 {name} 加载失败: {e}")
            return False

    def _ensure_executor_loaded(self, name: str):
        """
        确保指定执行器已加载
        如果未加载，尝试动态加载
        """
        if name in self._executor_classes:
            return

        for exec_name, module_path, class_name in self._executor_imports:
            if exec_name == name:
                self._load_executor(name, module_path, class_name)
                return

        logger.warning(f"未找到交易执行器配置: {name}")

    def get_executor(self, symbol: str) -> BaseExecutor:
        """
        获取交易执行器实例
        首次调用时会触发执行器的动态加载
        """
        from src.config.config_center import ConfigCenter
        config = ConfigCenter()
        source_name = config.get_trading_source(symbol)

        # 确保执行器已加载
        self._ensure_executor_loaded(source_name)

        # 如果指定的执行器不可用，抛出明确错误
        if source_name not in self._executor_classes:
            raise ValueError(f"交易执行器不可用: {source_name}")

        return self._get_executor(source_name, symbol)

    def _get_executor(self, source_name: str, symbol: Optional[str] = None) -> BaseExecutor:
        """获取或创建执行器实例"""
        if source_name not in self._executors:
            if source_name not in self._executor_classes:
                raise ValueError(f"交易执行器未注册: {source_name}")

            # 再次尝试加载
            self._ensure_executor_loaded(source_name)

            if source_name not in self._executor_classes:
                raise ValueError(f"交易执行器未注册: {source_name}")

            try:
                self._executors[source_name] = self._executor_classes[source_name]()
                logger.info(f"交易执行器实例已创建: {source_name}")
            except Exception as e:
                logger.error(f"创建交易执行器 {source_name} 失败: {e}")
                raise

        return self._executors[source_name]

    def get_all_available_executors(self) -> Dict[str, bool]:
        """
        获取所有执行器的可用性状态
        返回 {name: is_available}
        """
        result = {}
        for name, module_path, class_name in self._executor_imports:
            try:
                module = __import__(module_path, fromlist=[class_name])
                getattr(module, class_name)
                result[name] = True
            except Exception:
                result[name] = False
        return result


# 全局单例
executor_factory = ExecutorFactory()