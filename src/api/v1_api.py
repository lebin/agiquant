#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/v1_api.py

"""
API 版本 v1 路由聚合

所有 API 路由统一注册到此文件，
由 main.py 挂载到 /api/v1 前缀下。
"""

from fastapi import APIRouter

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
from .market_api import router as market_router
from .strategy_instance_api import router as strategy_instance_router
from .order_api import router as order_router
from .risk_api import router as risk_router
from .config_status_api import router as config_status_router
from .backtest_engine_api import router as backtest_engine_router
from .position_api import router as position_router

router = APIRouter(prefix="/v1")

# ==================== 注册所有路由 ====================
router.include_router(portfolio_router, prefix="/portfolio", tags=["投资组合"])
router.include_router(strategy_router, prefix="/strategy", tags=["策略管理"])
router.include_router(config_router, prefix="/config", tags=["配置管理"])
router.include_router(optimizer_router, prefix="/optimizer", tags=["参数优化"])
router.include_router(attribution_router, prefix="/attribution", tags=["归因分析"])
router.include_router(report_router, prefix="/report", tags=["报告生成"])
router.include_router(backtest_router, prefix="/backtest", tags=["回测"])
router.include_router(symbol_router, prefix="/symbol", tags=["代码规范"])
router.include_router(fee_router, prefix="/fee", tags=["费用计算"])
router.include_router(account_router, prefix="/accounts", tags=["账户管理"])
router.include_router(third_party_config_router, prefix="/config/third_party", tags=["第三方配置"])
router.include_router(market_router, prefix="/market", tags=["行情数据"])
router.include_router(strategy_instance_router, prefix="/strategy", tags=["策略实例"])
router.include_router(order_router, prefix="", tags=["订单管理"])
router.include_router(risk_router, prefix="", tags=["风险控制"])
router.include_router(config_status_router, prefix="/config", tags=["配置中心"])
router.include_router(backtest_engine_router, prefix="/backtest", tags=["回测引擎"])
router.include_router(position_router, prefix="", tags=["持仓管理"])
