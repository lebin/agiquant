#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/factors/__init__.py

"""
因子模块

功能：
1. 因子注册中心（FactorRegistry）
2. 因子计算引擎（FactorEngine）
3. 内置因子（33个：技术面17个 + 基本面16个）

设计原则：
- 因子可插拔式注册
- 计算带LRU缓存
- 支持自定义因子扩展
- 不依赖任何第三方数据源 SDK
"""

from .factor_registry import FactorRegistry
from .factor_engine import FactorEngine
from .builtin_factors import register_builtin_factors

__all__ = [
    'FactorRegistry',
    'FactorEngine',
    'register_builtin_factors',
]