#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/__init__.py

"""
配置层 - 统一配置管理

本模块提供系统所有配置的统一入口，包括：
- 环境变量配置（settings）
- 交易时段配置（TradingHours）
- 数据源/交易接口路由配置（ConfigCenter）
- 费用计算配置（FeeCalculator）
- 期货品种配置（FuturesConfigManager）

所有配置模块均不依赖任何第三方数据源 SDK。
"""

from .settings import settings
from .trading_hours import TradingHours
from .config_center import ConfigCenter
from .fee_calculator import FeeCalculator
from .futures_config_manager import FuturesConfigManager

__all__ = [
    'settings',
    'TradingHours',
    'ConfigCenter',
    'FeeCalculator',
    'FuturesConfigManager',
]