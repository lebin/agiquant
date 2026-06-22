#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/__init__.py

"""
内置数据源模块

功能：
1. 从本地 CSV 文件加载历史 K 线数据
2. 生成模拟数据（当本地数据不存在时）
3. 写入 CSV 数据文件
4. 从公开 API 获取实时行情（新浪/腾讯）
5. 模拟实时行情（备用方案）

设计原则：
- 所有功能不依赖任何第三方数据源 SDK
- 仅使用 Python 标准库和 pandas
- 开箱即用，无需额外配置
"""

from .data_loader import BuiltinDataLoader
from .data_generator import DataGenerator
from .data_writer import DataWriter
from .realtime_fetcher import RealtimeFetcher
from .realtime_simulator import RealtimeSimulator

__all__ = [
    'BuiltinDataLoader',
    'DataGenerator',
    'DataWriter',
    'RealtimeFetcher',
    'RealtimeSimulator',
]