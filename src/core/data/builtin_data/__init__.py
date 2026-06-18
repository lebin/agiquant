#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/__init__.py
"""
内置数据源模块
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