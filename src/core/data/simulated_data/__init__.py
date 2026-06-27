#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/simulated_data/__init__.py

"""
内置数据模块

功能：
1. 从本地 CSV 文件加载历史 K 线数据
2. K线仿真引擎（合规模式，默认关闭）
3. 生成模拟数据（备用模板）
4. 写入 CSV 数据文件
5. 实时行情仿真（完全自包含）

设计原则：
- 所有功能不依赖任何第三方数据源 SDK
- 仅使用 Python 标准库和 pandas
- 开箱即用，无需额外配置
- 合规模式确保数据不可逆向还原
"""

from .data_loader import BuiltinDataLoader
from .data_simulator import KLineSimulator
from .data_generator import DataGenerator
from .data_writer import DataWriter
from .realtime_simulator import RealtimeSimulator

__all__ = [
    'BuiltinDataLoader',
    'KLineSimulator',
    'DataGenerator',
    'DataWriter',
    'RealtimeSimulator',
]