#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/__init__.py

"""
API 层 - 按需导出

设计原则：
1. 所有 API 路由不依赖第三方数据源 SDK
2. 第三方功能通过懒加载调用 core 模块
3. 路由启动时不做任何认证
"""

# ==================== API 路由 ====================
from .v1_api import router as v1_router
from .portfolio_api import router as portfolio_router
from .strategy_api import router as strategy_router
from .config_api import router as config_router
from .optimizer_api import router as optimizer_router
from .attribution_api import router as attribution_router
from .report_api import router as report_router
from .backtest_api import router as backtest_router
from .symbol_api import router as symbol_router
from .fee_api import router as fee_router
from .account_api import router as account_router
from .third_party_config_api import router as third_party_config_router

# ==================== 依赖注入 ====================
from .dependencies import get_db_session, get_current_user

# ==================== 导出列表 ====================
__all__ = [
    # 路由
    'v1_router',
    'portfolio_router',
    'strategy_router',
    'config_router',
    'optimizer_router',
    'attribution_router',
    'report_router',
    'backtest_router',
    'symbol_router',
    'fee_router',
    'account_router',
    'third_party_config_router',
    # 依赖注入
    'get_db_session',
    'get_current_user',
]