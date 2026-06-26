#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/config/urls.py

"""
Django Admin URL 配置

功能说明：
1. 注册 Django Admin 原生管理界面
2. 注册所有自定义视图路由
3. 所有路由统一管理

设计原则：
- 使用 path() 定义路由
- 每个页面路径清晰易懂
- API 路由以 /api/ 开头便于区分
"""

from django.contrib import admin
from django.urls import path
from .. import views

urlpatterns = [
    # ============================================================
    # Django Admin 原生管理
    # ============================================================

    # 根路径：Django Admin 首页
    path("", admin.site.urls),

    # ============================================================
    # 1. 仪表盘 (Dashboard)
    # ============================================================

    # 仪表盘页面
    path("dashboard/", views.dashboard_view, name="dashboard"),
    # 仪表盘 API
    path("api/dashboard/stats/", views.dashboard_stats_api, name="dashboard_stats"),
    path("api/dashboard/returns/", views.dashboard_returns_api, name="dashboard_returns"),
    path("api/dashboard/allocation/", views.dashboard_allocation_api, name="dashboard_allocation"),

    # ============================================================
    # 2. 行情中心 + K线图
    # ============================================================

    # 行情中心页面
    path("market/", views.market_view, name="market"),
    # K线图页面
    path("kline/", views.kline_view, name="kline_default"),
    path("kline/<str:symbol>/", views.kline_view, name="kline"),
    # 行情数据 API
    path("api/market/data/", views.market_data_api, name="market_data"),
    path("api/kline/data/", views.kline_data_api, name="kline_data"),

    # ============================================================
    # 3. 策略管理 + 策略工坊 + 策略导出
    # ============================================================

    # 策略管理页面
    path("strategy/", views.strategy_view, name="strategy"),
    path("studio/", views.studio_view, name="studio"),
    path("export/", views.export_view, name="export"),
    # 策略管理 API
    path("api/strategy/list/", views.strategy_list_api, name="strategy_list"),
    path("api/strategy/<str:strategy_id>/<str:action>/", views.strategy_action_api, name="strategy_action"),
    # 策略工坊 API
    path("api/studio/save/", views.studio_save_api, name="studio_save"),
    path("api/studio/<str:strategy_id>/verify/", views.studio_verify_api, name="studio_verify"),
    path("api/studio/<str:strategy_id>/deploy/", views.studio_deploy_api, name="studio_deploy"),
    # 策略导出 API
    path("api/export/strategy/", views.export_strategy_api, name="export_strategy"),

    # ============================================================
    # 4. 回测分析 + 参数优化
    # ============================================================

    # 回测分析页面
    path("backtest/", views.backtest_view, name="backtest"),
    path("optimizer/", views.optimizer_view, name="optimizer"),
    # 回测分析 API
    path("api/backtest/run/", views.backtest_run_api, name="backtest_run"),
    path("api/backtest/tasks/", views.backtest_tasks_api, name="backtest_tasks"),
    # 参数优化 API
    path("api/optimizer/run/", views.optimizer_run_api, name="optimizer_run"),

    # ============================================================
    # 5. 投资组合 + 归因分析
    # ============================================================

    # 投资组合页面
    path("portfolio/", views.portfolio_view, name="portfolio"),
    path("attribution/", views.attribution_view, name="attribution"),
    # 投资组合 API
    path("api/portfolio/summary/", views.portfolio_summary_api, name="portfolio_summary"),
    path("api/portfolio/equity/", views.portfolio_equity_api, name="portfolio_equity"),
    # 归因分析 API
    path("api/attribution/data/", views.attribution_data_api, name="attribution_data"),

    # ============================================================
    # 6. 风险控制 + 熔断管理
    # ============================================================

    # 风险控制页面
    path("risk/", views.risk_view, name="risk"),
    path("circuit-breaker/", views.circuit_breaker_view, name="circuit_breaker"),

    # ============================================================
    # 7. 报告中心
    # ============================================================

    # 报告中心页面
    path("report/", views.report_view, name="report"),
    # 报告中心 API
    path("api/report/generate/", views.report_generate_api, name="report_generate"),

    # ============================================================
    # 8. 配置中心 + 数据源管理 + 因子库
    # ============================================================

    # 配置中心页面
    path("config/", views.config_view, name="config"),
    path("datasource/", views.datasource_view, name="datasource"),
    path("factors/", views.factors_view, name="factors"),
    # 配置中心 API
    path("api/config/datasource/list/", views.datasource_list_api, name="datasource_list"),
    path("api/config/datasource/<str:name>/check/", views.datasource_check_api, name="datasource_check"),
    path("api/config/factors/list/", views.factors_list_api, name="factors_list"),
    path("api/config/factors/evaluate/", views.factors_evaluate_api, name="factors_evaluate"),
]