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
4. 所有路由在 v1_api.py 中统一注册

包含模块：
- 认证管理: auth_api.py
- 投资组合: portfolio_api.py
- 策略管理: strategy_api.py, strategy_instance_api.py, custom_strategy_api.py
- 配置管理: config_api.py, config_status_api.py, third_party_config_api.py
- 优化管理: optimizer_api.py
- 归因分析: attribution_api.py
- 报告管理: report_api.py
- 回测管理: backtest_api.py, backtest_engine_api.py
- 代码规范: symbol_api.py
- 费用计算: fee_api.py
- 账户管理: account_api.py
- 行情数据: market_api.py, ws_market_api.py
- 实时推送: ws_trade_api.py, ws_monitor_api.py
- 订单管理: order_api.py
- 持仓管理: position_api.py
- 风险管理: risk_api.py
- 消息通知: notification_api.py
- 策略导出: export_api.py
- 因子管理: factor_api.py
- 审计日志: audit_api.py
- 健康检查: health_api.py
"""

# ============================================================
# API 路由
# ============================================================

from .v1_api import router as v1_router
from .auth_api import router as auth_router
from .portfolio_api import router as portfolio_router
from .strategy_api import router as strategy_router
from .strategy_instance_api import router as strategy_instance_router
from .config_api import router as config_router
from .config_status_api import router as config_status_router
from .third_party_config_api import router as third_party_config_router
from .optimizer_api import router as optimizer_router
from .attribution_api import router as attribution_router
from .report_api import router as report_router
from .backtest_api import router as backtest_router
from .backtest_engine_api import router as backtest_engine_router
from .symbol_api import router as symbol_router
from .fee_api import router as fee_router
from .account_api import router as account_router
from .market_api import router as market_router
from .ws_market_api import router as ws_market_router
from .ws_trade_api import router as ws_trade_router
from .ws_monitor_api import router as ws_monitor_router
from .order_api import router as order_router
from .position_api import router as position_router
from .risk_api import router as risk_router
from .notification_api import router as notification_router
from .export_api import router as export_router
from .factor_api import router as factor_router
from .audit_api import router as audit_router
from .health_api import router as health_router

# ============================================================
# 依赖注入（供外部使用）
# ============================================================

from .auth_api import get_current_user, get_current_active_user

# ============================================================
# 导出列表
# ============================================================

__all__ = [
    # 路由
    "v1_router",
    "auth_router",
    "portfolio_router",
    "strategy_router",
    "strategy_instance_router",
    "config_router",
    "config_status_router",
    "third_party_config_router",
    "optimizer_router",
    "attribution_router",
    "report_router",
    "backtest_router",
    "backtest_engine_router",
    "symbol_router",
    "fee_router",
    "account_router",
    "market_router",
    "ws_market_router",
    "ws_trade_router",
    "ws_monitor_router",
    "order_router",
    "position_router",
    "risk_router",
    "notification_router",
    "export_router",
    "factor_router",
    "audit_router",
    "health_router",
    # 依赖注入
    "get_current_user",
    "get_current_active_user",
]