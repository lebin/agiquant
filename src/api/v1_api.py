#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/v1_api.py

"""
API 版本 v1 路由聚合

所有 API 路由统一注册到此文件，
由 main.py 挂载到 /api/v1 前缀下。

功能分组：
- 投资组合管理: portfolio
- 策略管理: strategy
- 配置管理: config
- 参数优化: optimizer
- 归因分析: attribution
- 报告生成: report
- 回测管理: backtest
- 代码规范: symbol
- 费用计算: fee
- 账户管理: accounts
- 行情数据: market
- 订单管理: orders
- 风险管理: risk
- 持仓管理: positions
- 配置中心: config
- 回测引擎: backtest
- 第三方配置: config/third_party
- 策略实例: strategy/instances
"""

from fastapi import APIRouter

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
from .order_api import router as order_router
from .position_api import router as position_router
from .risk_api import router as risk_router
from .notification_api import router as notification_router
from .export_api import router as export_router
from .factor_api import router as factor_router
from .audit_api import router as audit_router
from .health_api import router as health_router
from .admin_api import router as admin_router
from .symbol_search_api import router as symbol_search_router
from .stop_loss_api import router as stop_loss_router
from .sector_api import router as sector_router
from .extreme_api import router as extreme_router
from .trade_analysis_api import router as trade_analysis_router
from .monthly_report_api import router as monthly_report_router
from .system_params_api import router as system_params_router
from .strategy_monitor_api import router as strategy_monitor_router
from .fund_monitor_api import router as fund_monitor_router
from .simulation_api import router as simulation_router
from .strategy_combo_api import router as strategy_combo_router

# ==================== 创建 v1 路由 ====================
router = APIRouter(prefix="/v1")

# ==================== 注册所有路由 ====================

# 认证管理

# 投资组合管理
router.include_router(portfolio_router, prefix="/portfolio", tags=["投资组合"])

# 策略管理
router.include_router(strategy_router, prefix="/strategy", tags=["策略管理"])
router.include_router(strategy_instance_router, prefix="/strategy", tags=["策略实例"])

# 配置管理
router.include_router(config_router, prefix="/config", tags=["配置管理"])
router.include_router(config_status_router, prefix="/config", tags=["配置中心"])
router.include_router(third_party_config_router, prefix="/config/third_party", tags=["第三方配置"])

# 参数优化
router.include_router(optimizer_router, prefix="/optimizer", tags=["参数优化"])

# 归因分析
router.include_router(attribution_router, prefix="/attribution", tags=["归因分析"])

# 报告生成
router.include_router(report_router, prefix="/report", tags=["报告生成"])

# 回测管理
router.include_router(backtest_router, prefix="/backtest", tags=["回测"])
router.include_router(backtest_engine_router, prefix="/backtest", tags=["回测引擎"])

# 代码规范
router.include_router(symbol_router, prefix="/symbol", tags=["代码规范"])

# 智能品种搜索
router.include_router(symbol_search_router, prefix="/symbol-search", tags=["品种搜索"])

# 费用计算
router.include_router(fee_router, prefix="/fee", tags=["费用计算"])

# 账户管理
router.include_router(account_router, prefix="/accounts", tags=["账户管理"])

# 行情数据
router.include_router(market_router, prefix="/market", tags=["行情数据"])

# 订单管理
router.include_router(order_router, prefix="", tags=["订单管理"])

# 持仓管理
router.include_router(position_router, prefix="", tags=["持仓管理"])

# 风险管理
router.include_router(risk_router, prefix="", tags=["风险控制"])

# 消息通知
router.include_router(notification_router, prefix="/notification", tags=["消息通知"])

# 策略导出
router.include_router(export_router, prefix="/export", tags=["策略导出"])

# 因子管理
router.include_router(factor_router, prefix="/factor", tags=["因子库"])

# 审计日志
router.include_router(audit_router, prefix="/audit", tags=["审计日志"])

# 健康检查
router.include_router(health_router, prefix="/health", tags=["系统健康"])

# 管理后台
router.include_router(admin_router, tags=["管理后台"])

# ==================== 新增模块 ====================

# 止损监控
router.include_router(stop_loss_router, prefix="/risk", tags=["止损监控"])

# 板块敞口
router.include_router(sector_router, prefix="/risk", tags=["板块敞口"])

# 极端事件
router.include_router(extreme_router, prefix="/risk", tags=["极端事件"])

# 成交分析
router.include_router(trade_analysis_router, prefix="/report", tags=["成交分析"])

# 月度报告
router.include_router(monthly_report_router, prefix="/report", tags=["月度报告"])

# 系统参数
router.include_router(system_params_router, prefix="/config", tags=["系统参数"])

# 策略监控
router.include_router(strategy_monitor_router, prefix="", tags=["策略监控"])

# 资金监控
router.include_router(fund_monitor_router, prefix="", tags=["资金监控"])

# 仿真验证
router.include_router(simulation_router, prefix="/strategy", tags=["仿真验证"])

# 策略组合
router.include_router(strategy_combo_router, prefix="/strategy", tags=["策略组合"])