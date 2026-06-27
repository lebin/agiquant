#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: admin_api.py
# 相对路径: src/api/admin_api.py
# 功能: 管理后台 RESTful API，为 Vue3 前端提供所有后台管理功能的接口
# 版本: v5.3.0
# 创建日期: 2026-06-27

"""
管理后台 API

为 Vue3 前端提供所有管理后台功能的 RESTful API。
复用现有业务逻辑层，使用 JWT 认证。

路由前缀: /api/admin
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import datetime

from .auth_api import get_current_user

router = APIRouter(prefix="/admin", tags=["管理后台"])


async def _safe_call(func, *args, **kwargs):
    try:
        import asyncio
        # If func is a coroutine function, await it directly
        if asyncio.iscoroutinefunction(func):
            return await func(*args, **kwargs)
        # Otherwise run in thread pool
        return await asyncio.to_thread(func, *args, **kwargs)
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 仪表盘
# ============================================================

@router.get("/dashboard/stats")
async def dashboard_stats(current_user: dict = Depends(get_current_user)):
    from src.api.portfolio_api import get_portfolio_summary
    return await _safe_call(get_portfolio_summary, current_user=current_user)


@router.get("/dashboard/returns")
async def dashboard_returns(
    days: int = Query(30),
    current_user: dict = Depends(get_current_user)
):
    from src.api.portfolio_api import get_equity_curve
    return await _safe_call(get_equity_curve, days=days)


@router.get("/dashboard/allocation")
async def dashboard_allocation(current_user: dict = Depends(get_current_user)):
    """获取资产配置数据（饼图用）"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text

    try:
        # 获取持仓数据计算资产配置
        rows = db_manager.fetch_all(text("""
            SELECT symbol, market_value FROM positions
            WHERE user_id = :user_id AND qty > 0
        """), {"user_id": str(current_user.get("user_id", "admin"))})

        if not rows:
            # 返回默认配置
            return {"code": 0, "data": [
                {"name": "现金", "value": 100},
            ]}

        # 按品种分类计算配置
        allocation = {}
        for row in rows:
            symbol = row.get('symbol', '')
            mv = float(row.get('market_value', 0))
            # 简单分类
            if any(c.isalpha() and c.islower() for c in symbol.split('.')[0]):
                category = "期货"
            elif symbol.isdigit() and len(symbol) == 6:
                category = "股票"
            elif symbol.startswith('5') or symbol.startswith('1'):
                category = "基金"
            else:
                category = "其他"
            allocation[category] = allocation.get(category, 0) + mv

        if allocation:
            total = sum(allocation.values())
            data = [{"name": k, "value": round(v / total * 100, 1) if total > 0 else 0}
                    for k, v in allocation.items()]
            return {"code": 0, "data": data}
        else:
            return {"code": 0, "data": [{"name": "现金", "value": 100}]}

    except Exception:
        return {"code": 0, "data": [{"name": "现金", "value": 100}]}


# ============================================================
# 行情
# ============================================================

@router.get("/market/indices")
async def market_indices(current_user: dict = Depends(get_current_user)):
    from src.core.data.data_source_factory import data_source_factory
    DEFAULT_INDICES = [
        ("zs_000001", "上证指数"), ("zs_399001", "深证成指"),
        ("zs_399006", "创业板指"), ("zs_000300", "沪深300"),
        ("zs_000016", "上证50"), ("zs_000905", "中证500"),
        ("zs_000852", "中证1000"),
    ]
    items = []
    for code, name in DEFAULT_INDICES:
        item = {"symbol": code, "name": name, "exchange": "INDEX", "market": "index"}
        try:
            ds = data_source_factory.get_data_source(code)
            tick = ds.get_full_tick([code])
            if tick and code in tick and tick[code] is not None:
                q = tick[code]
                prev = q.get('prev_close', q.get('close', 1))
                last = q.get('last_price', 0)
                chg = last - prev
                item["_realtime"] = {
                    "price": round(last, 2), "open": round(q.get('open', 0), 2),
                    "high": round(q.get('high', 0), 2), "low": round(q.get('low', 0), 2),
                    "prev_close": round(prev, 2), "change": round(chg, 2),
                    "change_pct": round((chg / prev * 100) if prev else 0, 2),
                    "volume": q.get('volume', 0), "amount": q.get('amount', 0),
                }
        except Exception:
            pass
        items.append(item)
    return {"code": 0, "data": {"items": items, "total": len(items)}}


@router.post("/market/batch-tick")
async def market_batch_tick(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    from src.core.data.data_source_factory import data_source_factory
    symbols = data.get("symbols", [])
    quotes = {}
    for symbol in symbols:
        try:
            ds = data_source_factory.get_data_source(symbol)
            tick = ds.get_full_tick([symbol])
            if tick and symbol in tick and tick[symbol] is not None:
                q = tick[symbol]
                prev = q.get('prev_close', q.get('close', 1))
                last = q.get('last_price', 0)
                chg = last - prev
                quotes[symbol] = {
                    "symbol": symbol, "price": round(last, 2),
                    "open": round(q.get('open', 0), 2),
                    "high": round(q.get('high', 0), 2),
                    "low": round(q.get('low', 0), 2),
                    "prev_close": round(prev, 2),
                    "change": round(chg, 2),
                    "change_pct": round((chg / prev * 100) if prev else 0, 2),
                    "volume": q.get('volume', 0), "amount": q.get('amount', 0),
                }
        except Exception:
            pass
    return {"code": 0, "data": quotes}


@router.get("/market/data")
async def market_data(
    keyword: Optional[str] = None,
    exchange: Optional[str] = None,
    market: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    from src.api.symbol_api import list_symbols
    return await _safe_call(list_symbols, keyword=keyword, market=market,
                      exchange=exchange, page=page, page_size=page_size)


# ============================================================
# K线
# ============================================================

@router.get("/kline/data")
async def kline_data(
    symbol: str,
    period: str = Query("1d"),
    limit: int = Query(300, ge=1, le=2000),
    current_user: dict = Depends(get_current_user)
):
    from src.api.market_api import get_kline_data
    return await _safe_call(get_kline_data, symbol=symbol, period=period, limit=limit,
                           start_date=None, end_date=None)


@router.get("/kline/tick/{symbol}")
async def kline_tick(symbol: str, current_user: dict = Depends(get_current_user)):
    from src.api.market_api import get_tick_data
    return await _safe_call(get_tick_data, symbol=symbol)


# ============================================================
# 策略
# ============================================================

@router.get("/strategy/list")
async def strategy_list(
    page: int = Query(1),
    page_size: int = Query(20),
    category: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.strategy_api import list_strategies
    return await _safe_call(list_strategies, page=page, page_size=page_size,
                      category=category, status=status)


@router.post("/strategy/{strategy_id}/{action}")
async def strategy_action(
    strategy_id: str, action: str,
    current_user: dict = Depends(get_current_user)
):
    from src.api.strategy_api import start_strategy, stop_strategy, pause_strategy, resume_strategy
    funcs = {"start": start_strategy, "stop": stop_strategy,
             "pause": pause_strategy, "resume": resume_strategy}
    func = funcs.get(action)
    if not func:
        return {"code": -1, "message": f"不支持的操作: {action}"}
    if action in ("start", "stop"):
        return await _safe_call(func, strategy_id=strategy_id, current_user=current_user)
    return await _safe_call(func, strategy_id=strategy_id)


@router.get("/strategy/plugins")
async def strategy_plugins(current_user: dict = Depends(get_current_user)):
    from src.core.strategy.plugin_manager import plugin_manager
    plugins = plugin_manager.list_plugins()
    return {"code": 0, "data": plugins}


# ============================================================
# 自定义策略
# ============================================================

@router.post("/custom-strategy/save")
async def custom_strategy_save(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.custom_strategy_api import save_strategy, StrategyCodeCreate
    return await _safe_call(save_strategy, data=StrategyCodeCreate(**data), current_user=current_user)


@router.post("/custom-strategy/{strategy_id}/verify")
async def custom_strategy_verify(
    strategy_id: str, current_user: dict = Depends(get_current_user)
):
    from src.api.custom_strategy_api import verify_strategy
    return await _safe_call(verify_strategy, strategy_id=strategy_id, current_user=current_user)


@router.post("/custom-strategy/{strategy_id}/deploy")
async def custom_strategy_deploy(
    strategy_id: str, data: dict = {},
    current_user: dict = Depends(get_current_user)
):
    from src.api.custom_strategy_api import deploy_strategy
    env = data.get("environment", "sim")
    return await _safe_call(deploy_strategy, strategy_id=strategy_id, environment=env, current_user=current_user)


# ============================================================
# 回测
# ============================================================

@router.post("/backtest/run")
async def backtest_run(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.backtest_engine_api import create_backtest_task, BacktestTaskCreate
    return await _safe_call(create_backtest_task, task=BacktestTaskCreate(**data), current_user=current_user)


@router.get("/backtest/tasks")
async def backtest_tasks(
    page: int = Query(1),
    page_size: int = Query(20),
    instance_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.backtest_engine_api import list_backtest_tasks
    return await _safe_call(list_backtest_tasks, page=page, page_size=page_size,
                      instance_id=instance_id, current_user=current_user)


# ============================================================
# 参数优化
# ============================================================

@router.post("/optimizer/run")
async def optimizer_run(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.optimizer_api import run_optimization, OptimizeRequest
    return await _safe_call(run_optimization, request=OptimizeRequest(**data), current_user=current_user)


@router.get("/optimizer/history")
async def optimizer_history(
    symbol: Optional[str] = None,
    limit: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    from src.api.optimizer_api import get_optimization_history
    return await _safe_call(get_optimization_history, symbol=symbol, limit=limit, current_user=current_user)


# ============================================================
# 投资组合 & 归因
# ============================================================

@router.get("/portfolio/summary")
async def portfolio_summary(current_user: dict = Depends(get_current_user)):
    from src.api.portfolio_api import get_portfolio_summary
    return await _safe_call(get_portfolio_summary, current_user=current_user)


@router.get("/portfolio/equity")
async def portfolio_equity(
    days: int = Query(30),
    current_user: dict = Depends(get_current_user)
):
    from src.api.portfolio_api import get_equity_curve
    return await _safe_call(get_equity_curve, days=days)


@router.get("/attribution/data")
async def attribution_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.attribution_api import get_attribution_report
    return await _safe_call(get_attribution_report, start_date=start_date, end_date=end_date)


# ============================================================
# 风险控制
# ============================================================

@router.get("/risk/rules")
async def risk_rules(
    page: int = Query(1),
    page_size: int = Query(20),
    rule_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.risk_api import list_risk_rules
    return await _safe_call(list_risk_rules, page=page, page_size=page_size,
                      rule_type=rule_type, current_user=current_user)


@router.post("/risk/rules")
async def risk_rule_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.risk_api import create_risk_rule, RiskRuleCreate
    return await _safe_call(create_risk_rule, rule=RiskRuleCreate(**data), current_user=current_user)


@router.post("/risk/rules/{rule_id}/enable")
async def risk_rule_enable(rule_id: int, current_user: dict = Depends(get_current_user)):
    from src.api.risk_api import enable_risk_rule
    return await _safe_call(enable_risk_rule, rule_id=rule_id, current_user=current_user)


@router.post("/risk/rules/{rule_id}/disable")
async def risk_rule_disable(rule_id: int, current_user: dict = Depends(get_current_user)):
    from src.api.risk_api import disable_risk_rule
    return await _safe_call(disable_risk_rule, rule_id=rule_id, current_user=current_user)


@router.delete("/risk/rules/{rule_id}")
async def risk_rule_delete(rule_id: int, current_user: dict = Depends(get_current_user)):
    from src.api.risk_api import delete_risk_rule
    return await _safe_call(delete_risk_rule, rule_id=rule_id, current_user=current_user)


@router.get("/risk/monitor")
async def risk_monitor(current_user: dict = Depends(get_current_user)):
    from src.api.risk_api import get_risk_monitor
    return await _safe_call(get_risk_monitor, current_user=current_user)


@router.get("/risk/circuit-breaker")
async def circuit_breaker_list(current_user: dict = Depends(get_current_user)):
    from src.api.risk_api import list_circuit_breaker_rules
    return await _safe_call(list_circuit_breaker_rules, current_user=current_user)


@router.post("/risk/circuit-breaker")
async def circuit_breaker_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.risk_api import create_circuit_breaker_rule, CircuitBreakerCreate
    return await _safe_call(create_circuit_breaker_rule, rule=CircuitBreakerCreate(**data), current_user=current_user)


@router.post("/risk/circuit-breaker/{rule_id}/reset")
async def circuit_breaker_reset(rule_id: int, current_user: dict = Depends(get_current_user)):
    from src.api.risk_api import reset_circuit_breaker
    return await _safe_call(reset_circuit_breaker, rule_id=rule_id, current_user=current_user)


# ============================================================
# 报告
# ============================================================

@router.post("/report/generate")
async def report_generate(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.report_api import generate_report, ReportRequest
    return await _safe_call(generate_report, request=ReportRequest(**data), current_user=current_user)


@router.get("/report/list")
async def report_list(current_user: dict = Depends(get_current_user)):
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        rows = db_manager.fetch_all(text("""
            SELECT * FROM notifications
            WHERE user_id = :uid AND type = 'report'
            ORDER BY created_at DESC LIMIT 20
        """), {"uid": current_user.get("user_id", "admin")})
        items = [dict(r) for r in rows] if rows else []
        return {"code": 0, "data": {"items": items, "total": len(items)}}
    except Exception:
        return {"code": 0, "data": {"items": [], "total": 0}}


@router.get("/report/schedules")
async def report_schedules(current_user: dict = Depends(get_current_user)):
    from src.api.report_api import list_schedules
    return await _safe_call(list_schedules, current_user=current_user)


@router.post("/report/schedule")
async def report_schedule_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.report_api import create_schedule_report, ScheduleReportRequest
    return await _safe_call(create_schedule_report, request=ScheduleReportRequest(**data), current_user=current_user)


@router.delete("/report/schedule/{schedule_id}")
async def report_schedule_delete(schedule_id: str, current_user: dict = Depends(get_current_user)):
    from src.api.report_api import delete_schedule
    return await _safe_call(delete_schedule, schedule_id=schedule_id, current_user=current_user)


# ============================================================
# 配置中心
# ============================================================

@router.get("/config/list")
async def config_list(current_user: dict = Depends(get_current_user)):
    from src.api.config_api import get_system_config
    return await _safe_call(get_system_config, current_user=current_user)


@router.get("/datasource/list")
async def datasource_list(current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import list_data_sources
    return await _safe_call(list_data_sources)


@router.post("/datasource/{name}/check")
async def datasource_check(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import check_data_source
    return await _safe_call(check_data_source, name=name)


@router.get("/third-party/list")
async def third_party_list(
    source_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.third_party_config_api import list_configs
    return await _safe_call(list_configs, source_type=source_type, current_user=current_user)


@router.post("/third-party/save")
async def third_party_save(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.third_party_config_api import update_config, ConfigRequest
    req = ConfigRequest(
        source_type=data.get("source_type", ""),
        config_name=data.get("config_name", "default"),
        config_data=data.get("config_data", {})
    )
    return await _safe_call(update_config, request=req, current_user=current_user)


@router.delete("/third-party/{config_id}")
async def third_party_delete(config_id: int, current_user: dict = Depends(get_current_user)):
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("DELETE FROM third_party_config WHERE id = :id"),
                           {"id": config_id})
        return {"code": 0, "message": "已删除"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 因子库
# ============================================================

@router.get("/factor/list")
async def factor_list(
    category: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.factor_api import list_factors
    return await _safe_call(list_factors, category=category)


@router.post("/factor/evaluate")
async def factor_evaluate(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.factor_api import evaluate_factor, FactorEvaluateRequest
    return await _safe_call(evaluate_factor, request=FactorEvaluateRequest(**data), current_user=current_user)


@router.post("/factor/register")
async def factor_register(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.factor_api import register_factor, FactorRegisterRequest
    if "formula" not in data:
        data["formula"] = "# 自定义因子公式\npass"
    return await _safe_call(register_factor, request=FactorRegisterRequest(**data), current_user=current_user)


# ============================================================
# 账户 / 订单 / 持仓
# ============================================================

@router.get("/account/list")
async def account_list(
    page: int = Query(1),
    page_size: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    from src.api.account_api import list_accounts
    return await _safe_call(list_accounts, page=page, page_size=page_size, current_user=current_user)


@router.get("/order/list")
async def order_list(
    page: int = Query(1),
    page_size: int = Query(20),
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    from src.api.order_api import list_orders
    return await _safe_call(list_orders, page=page, page_size=page_size,
                      status=status, current_user=current_user)


@router.get("/position/list")
async def position_list(
    page: int = Query(1),
    page_size: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    from src.api.position_api import list_positions
    return await _safe_call(list_positions, page=page, page_size=page_size, current_user=current_user)


# ============================================================
# 通知 & 审计
# ============================================================

@router.get("/notification/list")
async def notification_list(
    page: int = Query(1),
    page_size: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    from src.api.notification_api import get_notifications
    return await _safe_call(get_notifications, page=page, page_size=page_size)


@router.get("/audit/list")
async def audit_list(
    page: int = Query(1),
    page_size: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    from src.api.audit_api import get_audit_logs
    return await _safe_call(get_audit_logs, page=page, page_size=page_size)


# ============================================================
# 策略导出
# ============================================================

@router.post("/export")
async def strategy_export(
    data: dict, current_user: dict = Depends(get_current_user)
):
    from src.api.export_api import export_strategy, ExportRequest
    return await _safe_call(export_strategy, request=ExportRequest(**data), current_user=current_user)


# ============================================================
# WebSocket (行情推送)
# ============================================================
