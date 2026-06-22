#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/analysis/__init__.py

"""
分析模块

功能：
1. 投资组合管理（持仓、盈亏、权益曲线）
2. 绩效归因分析（按品种、信号类型、方向）
3. 策略报告生成

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用数据库存储历史数据
- 支持图表数据导出
"""

from .portfolio_manager import PortfolioManager
from .performance_attribution import PerformanceAttribution
from .report_generator import ReportGenerator

__all__ = [
    'PortfolioManager',
    'PerformanceAttribution',
    'ReportGenerator',
]