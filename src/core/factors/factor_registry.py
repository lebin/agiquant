#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/factors/factor_registry.py

"""
因子注册中心（单例模式）

功能：
1. 注册因子（内置/自定义）
2. 获取因子
3. 列出所有因子
4. 按分类筛选

设计原则：
- 单例模式全局唯一
- 支持运行时动态注册
- 线程安全
"""

from typing import Dict, List, Callable, Optional
import threading
from src.core.utils.logger import logger


class FactorRegistry:
    """因子注册中心（单例模式）"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance

    def _init(self):
        """初始化注册中心"""
        self._factors: Dict[str, Dict] = {}
        self._initialized = False

    def register(self, name: str, category: str, func: Callable,
                 params_schema: Dict = None, description: str = "") -> bool:
        """
        注册因子

        Args:
            name: 因子名称（唯一）
            category: 分类（technical/fundamental/sentiment/custom）
            func: 计算函数
            params_schema: 参数定义
            description: 描述

        Returns:
            True: 注册成功
            False: 注册失败（名称已存在）
        """
        if name in self._factors:
            logger.warning(f"因子已存在: {name}")
            return False

        self._factors[name] = {
            'name': name,
            'category': category,
            'func': func,
            'params_schema': params_schema or {},
            'description': description,
            'is_builtin': category != 'custom'
        }

        logger.debug(f"因子已注册: {name} ({category})")
        return True

    def get(self, name: str) -> Optional[Dict]:
        """获取因子定义"""
        return self._factors.get(name)

    def get_func(self, name: str) -> Optional[Callable]:
        """获取因子计算函数"""
        factor = self._factors.get(name)
        return factor.get('func') if factor else None

    def list(self, category: str = None) -> List[Dict]:
        """列出所有因子"""
        if category:
            return [v for k, v in self._factors.items() if v.get('category') == category]
        return list(self._factors.values())

    def list_names(self, category: str = None) -> List[str]:
        """列出所有因子名称"""
        factors = self.list(category)
        return [f['name'] for f in factors]

    def is_registered(self, name: str) -> bool:
        """检查因子是否已注册"""
        return name in self._factors

    def unregister(self, name: str) -> bool:
        """注销因子（仅允许自定义因子）"""
        factor = self._factors.get(name)
        if not factor:
            return False
        if factor.get('is_builtin'):
            logger.warning(f"内置因子不可注销: {name}")
            return False
        del self._factors[name]
        logger.info(f"因子已注销: {name}")
        return True

    def clear(self):
        """清空所有因子（内置因子除外）"""
        builtin_names = [k for k, v in self._factors.items() if v.get('is_builtin')]
        self._factors = {k: v for k, v in self._factors.items() if v.get('is_builtin')}
        logger.info(f"已清空自定义因子，保留 {len(builtin_names)} 个内置因子")