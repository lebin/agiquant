#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/config/urls.py

"""
Django Admin URL 配置

功能说明：
1. 注册 Django Admin 原生管理界面
2. 注册《AgiQuant 前端功能与业务流程说明书》中所有自定义视图路由
3. 所有路由统一管理

设计原则：
- 自定义路由必须在 admin.site.urls 之前注册
- 每个页面路径清晰易懂
- API 路由以 /api/ 开头便于区分
"""

from django.contrib import admin
from django.urls import path
from .. import views

urlpatterns = [
    # ============================================================
    # ★ 自定义视图路由（必须在 admin.site.urls 之前）
    # ============================================================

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
    # 2. 行情中心 (Market)
    # ============================================================

    # 行情中心页面
    path("market/", views.market_view, name="market"),
    # 行情数据 API
    path("api/market/data/", views.market_data_api, name="market_data"),
    path("api/market/indices/", views.market_indices_api, name="market_indices"),
    path("api/market/batch-tick/", views.market_batch_tick_api, name="market_batch_tick"),
    path("api/market/export/", views.market_export_api, name="market_export"),

    # ============================================================
    # 3. K线图 (Kline)
    # ============================================================

    # K线图页面
    path("kline/", lambda request: views.kline_view(request, symbol="zs_000001"), name="kline_default"),
    path("kline/<str:symbol>/", views.kline_view, name="kline"),
    # K线数据 API
    path("api/kline/data/", views.kline_data_api, name="kline_data"),

    # ============================================================
    # 4. 策略管理 (Strategy)
    # ============================================================

    # 策略管理页面
    path("strategy/", views.strategy_view, name="strategy"),
    # 策略管理 API
    path("api/strategy/list/", views.strategy_list_api, name="strategy_list"),
    path("api/strategy/<str:strategy_id>/<str:action>/", views.strategy_action_api, name="strategy_action"),

    # ============================================================
    # 5. 策略工坊 (Studio)
    # ============================================================

    # 策略工坊页面
    path("studio/", views.studio_view, name="studio"),
    # 策略工坊 API
    path("api/studio/save/", views.studio_save_api, name="studio_save"),
    path("api/studio/<str:strategy_id>/verify/", views.studio_verify_api, name="studio_verify"),
    path("api/studio/<str:strategy_id>/deploy/", views.studio_deploy_api, name="studio_deploy"),

    # ============================================================
    # 6. 策略导出 (Export)
    # ============================================================

    # 策略导出页面
    path("export/", views.export_view, name="export"),
    # 策略导出 API
    path("api/export/strategy/", views.export_strategy_api, name="export_strategy"),

    # ============================================================
    # 7. 回测分析 (Backtest)
    # ============================================================

    # 回测分析页面
    path("backtest/", views.backtest_view, name="backtest"),
    # 回测分析 API
    path("api/backtest/run/", views.backtest_run_api, name="backtest_run"),
    path("api/backtest/tasks/", views.backtest_tasks_api, name="backtest_tasks"),

    # ============================================================
    # 8. 参数优化 (Optimizer)
    # ============================================================

    # 参数优化页面
    path("optimizer/", views.optimizer_view, name="optimizer"),
    # 参数优化 API
    path("api/optimizer/run/", views.optimizer_run_api, name="optimizer_run"),
    path("api/optimizer/history/", views.optimizer_history_api, name="optimizer_history"),

    # ============================================================
    # 9. 归因分析 (Attribution)
    # ============================================================

    # 归因分析页面
    path("attribution/", views.attribution_view, name="attribution"),
    # 归因分析 API
    path("api/attribution/data/", views.attribution_data_api, name="attribution_data"),

    # ============================================================
    # 10. 投资组合 (Portfolio)
    # ============================================================

    # 投资组合页面
    path("portfolio/", views.portfolio_view, name="portfolio"),
    # 投资组合 API
    path("api/portfolio/summary/", views.portfolio_summary_api, name="portfolio_summary"),
    path("api/portfolio/equity/", views.portfolio_equity_api, name="portfolio_equity"),

    # ============================================================
    # 11. 风险控制 (Risk)
    # ============================================================

    # 风险控制页面
    path("risk/", views.risk_view, name="risk"),
    # 风险控制 API
    path("api/risk/rules/", views.risk_rules_list_api, name="risk_rules_list"),
    path("api/risk/rules/<int:rule_id>/enable/", views.risk_rule_enable_api, name="risk_rule_enable"),
    path("api/risk/rules/<int:rule_id>/disable/", views.risk_rule_disable_api, name="risk_rule_disable"),
    path("api/risk/rules/create/", views.risk_rule_create_api, name="risk_rule_create"),
    path("api/risk/rules/<int:rule_id>/update/", views.risk_rule_update_api, name="risk_rule_update"),
    path("api/risk/rules/<int:rule_id>/delete/", views.risk_rule_delete_api, name="risk_rule_delete"),
    path("api/risk/monitor/", views.risk_monitor_api, name="risk_monitor"),

    # ============================================================
    # 12. 熔断管理 (Circuit Breaker)
    # ============================================================

    # 熔断管理页面
    path("circuit-breaker/", views.circuit_breaker_view, name="circuit_breaker"),
    # 熔断管理 API
    path("api/circuit-breaker/rules/", views.circuit_breaker_rules_api, name="circuit_breaker_rules"),
    path("api/circuit-breaker/rules/create/", views.circuit_breaker_create_api, name="circuit_breaker_create"),
    path("api/circuit-breaker/rules/<int:rule_id>/reset/", views.circuit_breaker_reset_api, name="circuit_breaker_reset"),

    # ============================================================
    # 13. 报告中心 (Report)
    # ============================================================

    # 报告中心页面
    path("report/", views.report_view, name="report"),
    # 报告中心 API
    path("api/report/generate/", views.report_generate_api, name="report_generate"),
    path("api/report/list/", views.report_list_api, name="report_list"),
    path("api/report/schedules/", views.report_schedules_api, name="report_schedules"),
    path("api/report/schedule/create/", views.report_schedule_create_api, name="report_schedule_create"),
    path("api/report/schedule/<str:schedule_id>/delete/", views.report_schedule_delete_api, name="report_schedule_delete"),

    # ============================================================
    # 14. 配置中心 (Config)
    # ============================================================

    # 配置中心页面
    path("config/", views.config_view, name="config"),
    # 配置中心 API
    path("api/config/third_party/list/", views.third_party_config_list_api, name="third_party_config_list"),
    path("api/config/third_party/save/", views.third_party_config_save_api, name="third_party_config_save"),
    path("api/config/third_party/<int:config_id>/delete/", views.third_party_config_delete_api, name="third_party_config_delete"),

    # ============================================================
    # 15. 数据源管理 (Datasource)
    # ============================================================

    # 数据源管理页面
    path("datasource/", views.datasource_view, name="datasource"),
    # 数据源管理 API
    path("api/config/datasource/list/", views.datasource_list_api, name="datasource_list"),
    path("api/config/datasource/<str:name>/check/", views.datasource_check_api, name="datasource_check"),

    # ============================================================
    # 16. 因子库管理 (Factors)
    # ============================================================

    # 因子库管理页面
    path("factors/", views.factors_view, name="factors"),
    # 因子库管理 API
    path("api/config/factors/list/", views.factors_list_api, name="factors_list"),
    path("api/config/factors/evaluate/", views.factors_evaluate_api, name="factors_evaluate"),
    path("api/config/factors/register/", views.factors_register_api, name="factors_register"),

    # ============================================================
    # ★ Django Admin 原生管理（必须放在最后）
    # ============================================================

    # Django Admin 根路径
    path("", admin.site.urls),
]