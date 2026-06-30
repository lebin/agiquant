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
    result = await _safe_call(list_symbols, keyword=keyword, market=market,
                      exchange=exchange, page=page, page_size=page_size)

    # _safe_call 返回错误时直接返回
    if isinstance(result, dict) and result.get("code") == -1:
        return result

    # 为每个品种添加 symbol 字段（前端行情表格依赖此字段）
    items = result.get("items", []) if isinstance(result, dict) else []
    for item in items:
        if "symbol" not in item:
            item["symbol"] = item.get("full_symbol", item.get("code", ""))

    return {
        "code": 0,
        "data": {
            "items": items,
            "total": result.get("total", 0) if isinstance(result, dict) else 0,
            "page": result.get("page", page) if isinstance(result, dict) else page,
            "page_size": result.get("page_size", page_size) if isinstance(result, dict) else page_size,
            "total_pages": result.get("total_pages", 0) if isinstance(result, dict) else 0,
        }
    }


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
    try:
        task = BacktestTaskCreate(**data)
    except Exception as e:
        return {"code": -1, "message": f"参数校验失败: {e}"}
    return await _safe_call(create_backtest_task, task=task, current_user=current_user)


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
    try:
        request = OptimizeRequest(**data)
    except Exception as e:
        return {"code": -1, "message": f"参数校验失败: {e}"}
    return await _safe_call(run_optimization, request=request, current_user=current_user)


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


# ============================================================
# 网关优先级配置
# ============================================================

@router.get("/gateway/priorities")
async def gateway_priorities(
    gateway_type: str = Query("market_data"),
    market_type: Optional[str] = None,
    usage_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取网关优先级配置"""
    from src.core.storage.database import db_manager
    try:
        items = db_manager.get_gateway_priorities(gateway_type, market_type, usage_type)
        return {"code": 0, "data": {"items": items, "total": len(items)}}
    except Exception as e:
        return {"code": -1, "message": str(e), "data": {"items": [], "total": 0}}


@router.post("/gateway/priorities")
async def gateway_priorities_save(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """保存网关优先级配置（全量替换）"""
    from src.core.storage.database import db_manager
    try:
        gateway_type = data.get("gateway_type", "market_data")
        market_type = data.get("market_type", "")
        usage_type = data.get("usage_type", "realtime")
        items = data.get("items", [])
        if not market_type:
            return {"code": -1, "message": "market_type 不能为空"}
        db_manager.save_gateway_priorities(gateway_type, market_type, usage_type, items)

        # 同步到网关运行时（重新加载优先级列表）
        if gateway_type == "market_data":
            from src.core.data.market_data_gateway import market_data_gateway
            # 清除缓存使下次选择重新从数据库加载
            # 网关的 _get_priority_list 每次都会重新查询，无需额外操作
        elif gateway_type == "trading":
            from src.core.execution.trading_gateway import trading_gateway

        return {"code": 0, "message": "优先级配置已保存"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.get("/gateway/routing-status")
async def gateway_routing_status(current_user: dict = Depends(get_current_user)):
    """获取网关路由状态（当前活跃的数据源和交易接口）"""
    result = {"market_data": None, "trading": None}
    try:
        from src.core.data.market_data_gateway import market_data_gateway
        result["market_data"] = market_data_gateway.get_routing_status()
    except Exception as e:
        result["market_data"] = {"error": str(e)}
    try:
        from src.core.execution.trading_gateway import trading_gateway
        result["trading"] = trading_gateway.get_routing_status()
    except Exception as e:
        result["trading"] = {"error": str(e)}
    return {"code": 0, "data": result}


@router.get("/gateway/default-priorities")
async def gateway_default_priorities(
    gateway_type: str = Query("market_data"),
    current_user: dict = Depends(get_current_user)
):
    """获取网关默认（硬编码）优先级配置"""
    if gateway_type == "market_data":
        from src.core.data.market_data_gateway import REALTIME_PRIORITY, HISTORY_PRIORITY
        return {"code": 0, "data": {"realtime": REALTIME_PRIORITY, "history": HISTORY_PRIORITY}}
    elif gateway_type == "trading":
        from src.core.execution.trading_gateway import TRADING_PRIORITY
        return {"code": 0, "data": {"trade": TRADING_PRIORITY}}
    else:
        return {"code": -1, "message": f"未知网关类型: {gateway_type}"}


@router.post("/gateway/reset-priorities")
async def gateway_reset_priorities(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """重置网关优先级为默认配置（删除数据库中的自定义配置）"""
    from src.core.storage.database import db_manager
    from src.core.storage.orm.models import GatewayPriorityConfigModel
    try:
        gateway_type = data.get("gateway_type", "market_data")
        market_type = data.get("market_type")
        usage_type = data.get("usage_type")
        with db_manager.get_session() as session:
            query = session.query(GatewayPriorityConfigModel).filter(
                GatewayPriorityConfigModel.gateway_type == gateway_type
            )
            if market_type:
                query = query.filter(GatewayPriorityConfigModel.market_type == market_type)
            if usage_type:
                query = query.filter(GatewayPriorityConfigModel.usage_type == usage_type)
            query.delete()
            session.commit()
        return {"code": 0, "message": "优先级已重置为默认配置"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 交易接口配置管理
# ============================================================

@router.get("/trading-interface-configs")
async def trading_interface_config_list(
    executor_type: Optional[str] = None,
    account_mode: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """列出交易接口配置"""
    from src.core.storage.database import db_manager
    try:
        user_id = current_user.get("user_id", "")
        configs = db_manager.list_trading_interface_configs(
            user_id=user_id,
            executor_type=executor_type,
            account_mode=account_mode,
            is_enabled=None  # 返回所有（含禁用的）
        )
        return {"code": 0, "data": {"items": configs, "total": len(configs)}}
    except Exception as e:
        return {"code": -1, "message": str(e), "data": {"items": [], "total": 0}}


@router.post("/trading-interface-configs")
async def trading_interface_config_create(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """创建交易接口配置"""
    from src.core.storage.database import db_manager
    import json
    try:
        user_id = current_user.get("user_id", "")
        extra = data.get("extra_config", {})
        if isinstance(extra, dict):
            extra = json.dumps(extra)
        config_data = {
            "config_name": data.get("config_name", ""),
            "executor_type": data.get("executor_type", ""),
            "account_mode": data.get("account_mode", "external_sim"),
            "market_types": data.get("market_types", "futures"),
            "third_party_config_id": data.get("third_party_config_id"),
            "extra_config": extra,
            "is_default": data.get("is_default", 0),
            "is_enabled": data.get("is_enabled", 1),
            "priority_order": data.get("priority_order", 0),
            "user_id": user_id,
            "description": data.get("description", ""),
        }
        if not config_data["config_name"] or not config_data["executor_type"]:
            return {"code": -1, "message": "config_name 和 executor_type 不能为空"}
        config_id = db_manager.create_trading_interface_config(config_data)
        return {"code": 0, "message": "交易接口配置已创建", "data": {"id": config_id}}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.put("/trading-interface-configs/{config_id}")
async def trading_interface_config_update(
    config_id: int,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """更新交易接口配置"""
    from src.core.storage.database import db_manager
    import json
    try:
        extra = data.get("extra_config", {})
        if isinstance(extra, dict):
            extra = json.dumps(extra)
        update_data = {k: v for k, v in data.items() if k != 'id' and v is not None}
        if extra is not None:
            update_data['extra_config'] = extra
        ok = db_manager.update_trading_interface_config(config_id, update_data)
        if ok:
            return {"code": 0, "message": "交易接口配置已更新"}
        return {"code": -1, "message": "更新失败，配置不存在"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.delete("/trading-interface-configs/{config_id}")
async def trading_interface_config_delete(
    config_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除交易接口配置"""
    from src.core.storage.database import db_manager
    try:
        ok = db_manager.delete_trading_interface_config(config_id)
        if ok:
            return {"code": 0, "message": "交易接口配置已删除"}
        return {"code": -1, "message": "删除失败，配置不存在"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.get("/datasource/list")
async def datasource_list(current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import list_data_sources
    return await _safe_call(list_data_sources)


@router.post("/datasource/{name}/check")
async def datasource_check(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import check_data_source
    return await _safe_call(check_data_source, name=name)


@router.post("/datasource/{name}/enable")
async def datasource_enable(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import enable_data_source
    return await _safe_call(enable_data_source, name=name, current_user=current_user)


@router.post("/datasource/{name}/disable")
async def datasource_disable(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import disable_data_source
    return await _safe_call(disable_data_source, name=name, current_user=current_user)


@router.put("/datasource/{name}/config")
async def datasource_save_config(name: str, data: dict, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import save_data_source_config
    return await _safe_call(save_data_source_config, name=name, config=data, current_user=current_user)


@router.get("/datasource/{name}/config-template")
async def datasource_config_template(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import get_data_source_config_template
    return await _safe_call(get_data_source_config_template, name=name)


@router.get("/trading-interface/list")
async def trading_interface_list(current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import list_trading_interfaces
    result = await _safe_call(list_trading_interfaces)
    if isinstance(result, dict) and 'items' in result and 'code' not in result:
        return {"code": 0, "data": result}
    return result


@router.post("/trading-interface/{name}/check")
async def trading_interface_check(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import check_trading_interface
    return await _safe_call(check_trading_interface, name=name)


@router.put("/trading-interface/{name}/config")
async def trading_interface_save_config(name: str, data: dict, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import save_trading_interface_config
    return await _safe_call(save_trading_interface_config, name=name, config=data, current_user=current_user)


@router.get("/trading-interface/{name}/config-template")
async def trading_interface_config_template(name: str, current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import get_trading_interface_config_template
    return await _safe_call(get_trading_interface_config_template, name=name)


@router.get("/market/sectors")
async def market_sectors(current_user: dict = Depends(get_current_user)):
    from src.api.config_status_api import get_market_sectors
    return await _safe_call(get_market_sectors)


@router.get("/market/ai-analysis/{symbol}")
async def market_ai_analysis(
    symbol: str,
    period: str = Query("1d"),
    current_user: dict = Depends(get_current_user)
):
    from src.api.config_status_api import get_market_ai_analysis
    return await _safe_call(get_market_ai_analysis, symbol=symbol, period=period)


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
# 用户管理
# ============================================================

@router.get("/users")
async def admin_user_list(
    page: int = Query(1),
    page_size: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    """获取用户列表（需要管理员权限）"""
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="无权限")
    from src.auth.service import auth_service
    items, total = auth_service.list_users(page, page_size)
    return {"code": 0, "data": {"items": items, "total": total}}


@router.post("/users")
async def admin_user_create(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """创建用户（需要管理员权限）"""
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="无权限")
    from src.auth.service import auth_service
    username = data.get("username", "")
    password = data.get("password", "")
    email = data.get("email", "")
    if not username or not password:
        return {"code": -1, "message": "用户名和密码不能为空"}
    existing = auth_service.get_user_by_username(username)
    if existing:
        return {"code": -1, "message": "用户名已存在"}
    role = data.get("role", "viewer")
    is_staff = role in ("admin", "superadmin")
    is_superuser = (role == "superadmin")
    user_obj = auth_service.create_user(username, password, email, role=role,
                                        is_staff=is_staff, is_superuser=is_superuser)
    return {"code": 0, "message": "用户创建成功", "data": user_obj.to_dict()}


@router.put("/users/{user_id}")
async def admin_user_update(
    user_id: int,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """更新用户信息（需要管理员权限）"""
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="无权限")
    from src.auth.service import auth_service
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        updates = []
        params = {"id": user_id}
        for field in ["email", "role"]:
            if field in data and data[field] is not None:
                updates.append(f"{field} = :{field}")
                params[field] = data[field]
        if "is_active" in data and data["is_active"] is not None:
            updates.append("is_active = :is_active")
            params["is_active"] = 1 if data["is_active"] else 0
        if "password" in data and data["password"]:
            # 通过auth_service更新密码
            auth_service.update_password(user_id, data["password"])
        if updates:
            updates.append("updated_at = datetime('now')")
            db_manager.execute(text(
                f"UPDATE users SET {', '.join(updates)} WHERE id = :id"
            ), params)
        return {"code": 0, "message": "用户已更新"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.delete("/users/{user_id}")
async def admin_user_delete(
    user_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除用户（需要管理员权限，不能删除自己）"""
    if not current_user.get("is_staff"):
        raise HTTPException(status_code=403, detail="无权限")
    if int(current_user.get("user_id", 0)) == user_id:
        return {"code": -1, "message": "不能删除自己"}
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
        return {"code": 0, "message": "用户已删除"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 交易信号
# ============================================================

@router.get("/trade/signals")
async def trade_signals(
    page: int = Query(1),
    page_size: int = Query(20),
    status: Optional[str] = None,
    plan_name: Optional[str] = None,
    symbol: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取交易信号列表，支持状态/计划/品种筛选"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        conditions = []
        params = {"uid": current_user.get("user_id", "admin"),
                   "limit": page_size, "offset": (page - 1) * page_size}
        if status:
            conditions.append("status = :status")
            params["status"] = status
        if plan_name:
            conditions.append("plan_name LIKE :plan_name")
            params["plan_name"] = f"%{plan_name}%"
        if symbol:
            conditions.append("symbol LIKE :symbol")
            params["symbol"] = f"%{symbol}%"
        where_clause = "WHERE user_id = :uid" + (" AND " + " AND ".join(conditions) if conditions else "")
        # 从 orders 表查询信号数据
        rows = db_manager.fetch_all(text(f"""
            SELECT id, created_at, strategy_name as plan_name, symbol, side as direction,
                   quantity, order_type as price_type, price, status, order_id
            FROM orders {where_clause}
            ORDER BY created_at DESC LIMIT :limit OFFSET :offset
        """), params)
        total_row = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as cnt FROM orders {where_clause}
        """), params)
        items = [dict(r) for r in rows] if rows else []
        total = total_row['cnt'] if total_row else 0
        return {"code": 0, "data": {"items": items, "total": total}}
    except Exception as e:
        return {"code": -1, "message": str(e), "data": {"items": [], "total": 0}}


@router.post("/trade/signals/{signal_id}/approve")
async def signal_approve(signal_id: int, current_user: dict = Depends(get_current_user)):
    """批准交易信号"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text(
            "UPDATE orders SET status = 'approved', updated_at = datetime('now') WHERE id = :id AND status = 'pending'"
        ), {"id": signal_id})
        return {"code": 0, "message": "信号已批准"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.post("/trade/signals/{signal_id}/reject")
async def signal_reject(signal_id: int, current_user: dict = Depends(get_current_user)):
    """拒绝交易信号"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text(
            "UPDATE orders SET status = 'rejected', updated_at = datetime('now') WHERE id = :id AND status = 'pending'"
        ), {"id": signal_id})
        return {"code": 0, "message": "信号已拒绝"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.put("/trade/signals/{signal_id}")
async def signal_update(
    signal_id: int, data: dict,
    current_user: dict = Depends(get_current_user)
):
    """修改交易信号"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        updates = []
        params = {"id": signal_id}
        for field in ["quantity", "price", "order_type", "price_type"]:
            if field in data and data[field] is not None:
                updates.append(f"{field} = :{field}")
                params[field] = data[field]
        if updates:
            updates.append("updated_at = datetime('now')")
            db_manager.execute(text(
                f"UPDATE orders SET {', '.join(updates)} WHERE id = :id"
            ), params)
        return {"code": 0, "message": "信号已修改"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.post("/trade/signals/batch-approve")
async def signal_batch_approve(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """批量批准信号"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    ids = data.get("ids", [])
    try:
        for sid in ids:
            db_manager.execute(text(
                "UPDATE orders SET status = 'approved', updated_at = datetime('now') WHERE id = :id AND status = 'pending'"
            ), {"id": sid})
        return {"code": 0, "message": f"已批准 {len(ids)} 个信号"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.post("/trade/signals/batch-reject")
async def signal_batch_reject(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """批量拒绝信号"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    ids = data.get("ids", [])
    try:
        for sid in ids:
            db_manager.execute(text(
                "UPDATE orders SET status = 'rejected', updated_at = datetime('now') WHERE id = :id AND status = 'pending'"
            ), {"id": sid})
        return {"code": 0, "message": f"已拒绝 {len(ids)} 个信号"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 交易计划
# ============================================================

@router.get("/trade/plans")
async def trade_plans(
    page: int = Query(1),
    page_size: int = Query(20),
    status: Optional[str] = None,
    mode: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取交易计划列表"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        conditions = []
        params = {"uid": current_user.get("user_id", "admin"),
                   "limit": page_size, "offset": (page - 1) * page_size}
        if status:
            conditions.append("s.status = :status")
            params["status"] = status
        if mode:
            conditions.append("s.mode = :mode")
            params["mode"] = mode
        where_clause = "WHERE s.user_id = :uid" + (" AND " + " AND ".join(conditions) if conditions else "")
        rows = db_manager.fetch_all(text(f"""
            SELECT s.id, s.name, s.template_name, s.account_name, s.mode, s.status,
                   s.daily_pnl, s.total_pnl, s.start_time, s.capital_used,
                   s.template_id, s.account_id
            FROM trade_plans s {where_clause}
            ORDER BY s.created_at DESC LIMIT :limit OFFSET :offset
        """), params)
        total_row = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as cnt FROM trade_plans s {where_clause}
        """), params)
        items = [dict(r) for r in rows] if rows else []
        total = total_row['cnt'] if total_row else 0
        return {"code": 0, "data": {"items": items, "total": total}}
    except Exception:
        # 表可能不存在，返回空
        return {"code": 0, "data": {"items": [], "total": 0}}


@router.post("/trade/plans")
async def trade_plan_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """创建交易计划"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("""
            INSERT INTO trade_plans (user_id, name, template_id, template_name,
                   account_id, account_name, mode, status, daily_pnl, total_pnl,
                   capital_used, created_at)
            VALUES (:uid, :name, :template_id, :template_name, :account_id,
                    :account_name, :mode, 'editing', 0, 0, :capital, datetime('now'))
        """), {
            "uid": current_user.get("user_id", "admin"),
            "name": data.get("name", ""),
            "template_id": data.get("template_id"),
            "template_name": data.get("template_name", ""),
            "account_id": data.get("account_id"),
            "account_name": data.get("account_name", ""),
            "mode": data.get("mode", "simulated"),
            "capital": data.get("capital_used", 0)
        })
        return {"code": 0, "message": "计划创建成功"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.post("/trade/plans/{plan_id}/{action}")
async def trade_plan_action(
    plan_id: int, action: str,
    current_user: dict = Depends(get_current_user)
):
    """交易计划操作: start/pause/resume/stop"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    status_map = {
        "start": "live", "pause": "paused", "resume": "live", "stop": "terminated"
    }
    new_status = status_map.get(action)
    if not new_status:
        return {"code": -1, "message": f"不支持的操作: {action}"}
    try:
        db_manager.execute(text(
            "UPDATE trade_plans SET status = :status, updated_at = datetime('now') WHERE id = :id"
        ), {"id": plan_id, "status": new_status})
        return {"code": 0, "message": f"计划已{action}"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.get("/trade/plans/{plan_id}")
async def trade_plan_detail(plan_id: int, current_user: dict = Depends(get_current_user)):
    """获取交易计划详情"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        row = db_manager.fetch_one(text(
            "SELECT * FROM trade_plans WHERE id = :id"
        ), {"id": plan_id})
        if not row:
            return {"code": -1, "message": "计划不存在"}
        return {"code": 0, "data": dict(row)}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 成交明细
# ============================================================

@router.get("/trade/executions")
async def trade_executions(
    page: int = Query(1),
    page_size: int = Query(20),
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    symbol: Optional[str] = None,
    direction: Optional[str] = None,
    plan_name: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取成交明细列表"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        conditions = []
        params = {"uid": current_user.get("user_id", "admin"),
                   "limit": page_size, "offset": (page - 1) * page_size}
        if date_from:
            conditions.append("timestamp >= :date_from")
            params["date_from"] = date_from
        if date_to:
            conditions.append("timestamp <= :date_to")
            params["date_to"] = date_to
        if symbol:
            conditions.append("symbol LIKE :symbol")
            params["symbol"] = f"%{symbol}%"
        if direction:
            conditions.append("side = :direction")
            params["direction"] = direction
        if plan_name:
            conditions.append("strategy_id LIKE :plan_name")
            params["plan_name"] = f"%{plan_name}%"
        where_clause = "WHERE user_id = :uid" + (" AND " + " AND ".join(conditions) if conditions else "")
        # 优先从 trades 表，fallback 到 orders 中已成交的
        rows = db_manager.fetch_all(text(f"""
            SELECT id, timestamp as time, symbol, side as direction, quantity as volume,
                   price, commission as fee, strategy_id as plan_name, order_id
            FROM trades {where_clause}
            ORDER BY timestamp DESC LIMIT :limit OFFSET :offset
        """), params)
        total_row = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as cnt FROM trades {where_clause}
        """), params)
        items = [dict(r) for r in rows] if rows else []
        total = total_row['cnt'] if total_row else 0
        return {"code": 0, "data": {"items": items, "total": total}}
    except Exception:
        return {"code": 0, "data": {"items": [], "total": 0}}


# ============================================================
# 交易模板
# ============================================================

@router.get("/trade/templates")
async def trade_templates(
    page: int = Query(1),
    page_size: int = Query(20),
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取交易模板列表"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        conditions = []
        params = {"uid": current_user.get("user_id", "admin"),
                   "limit": page_size, "offset": (page - 1) * page_size}
        if status:
            conditions.append("status = :status")
            params["status"] = status
        where_clause = "WHERE user_id = :uid" + (" AND " + " AND ".join(conditions) if conditions else "")
        rows = db_manager.fetch_all(text(f"""
            SELECT id, name, signal_source, capital_summary, risk_summary, version,
                   status, signal_type, signal_id, alloc_type, capital,
                   max_single, stop_loss, stop_profit, max_drawdown, gann_mode, created_at
            FROM trade_templates {where_clause}
            ORDER BY created_at DESC LIMIT :limit OFFSET :offset
        """), params)
        items = [dict(r) for r in rows] if rows else []
        total = len(items)
        return {"code": 0, "data": {"items": items, "total": total}}
    except Exception:
        return {"code": 0, "data": {"items": [], "total": 0}}


@router.post("/trade/templates")
async def trade_template_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """创建交易模板"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("""
            INSERT INTO trade_templates (user_id, name, signal_type, signal_id, signal_source,
                   alloc_type, capital, max_single, stop_loss, stop_profit,
                   max_drawdown, gann_mode, capital_summary, risk_summary,
                   version, status, created_at)
            VALUES (:uid, :name, :signal_type, :signal_id, :signal_source,
                    :alloc_type, :capital, :max_single, :stop_loss, :stop_profit,
                    :max_drawdown, :gann_mode, :capital_summary, :risk_summary,
                    1, 'draft', datetime('now'))
        """), {
            "uid": current_user.get("user_id", "admin"),
            "name": data.get("name", ""),
            "signal_type": data.get("signal_type", "instance"),
            "signal_id": data.get("signal_id"),
            "signal_source": data.get("signal_source", ""),
            "alloc_type": data.get("alloc_type", "ratio"),
            "capital": data.get("capital", 0),
            "max_single": data.get("max_single", 20),
            "stop_loss": data.get("stop_loss", 5),
            "stop_profit": data.get("stop_profit", 15),
            "max_drawdown": data.get("max_drawdown", 15),
            "gann_mode": 1 if data.get("gann_mode") else 0,
            "capital_summary": data.get("capital_summary", ""),
            "risk_summary": data.get("risk_summary", "")
        })
        return {"code": 0, "message": "模板创建成功"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.delete("/trade/templates/{template_id}")
async def trade_template_delete(template_id: int, current_user: dict = Depends(get_current_user)):
    """删除交易模板"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("DELETE FROM trade_templates WHERE id = :id"), {"id": template_id})
        return {"code": 0, "message": "模板已删除"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 策略组合
# ============================================================

@router.get("/strategy/combos")
async def strategy_combos(
    page: int = Query(1),
    page_size: int = Query(20),
    current_user: dict = Depends(get_current_user)
):
    """获取策略组合列表"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        params = {"uid": current_user.get("user_id", "admin"),
                   "limit": page_size, "offset": (page - 1) * page_size}
        rows = db_manager.fetch_all(text("""
            SELECT id, name, member_count, fusion_rule, status, created_at
            FROM strategy_combos WHERE user_id = :uid
            ORDER BY created_at DESC LIMIT :limit OFFSET :offset
        """), params)
        items = [dict(r) for r in rows] if rows else []
        total = len(items)
        return {"code": 0, "data": {"items": items, "total": total}}
    except Exception:
        return {"code": 0, "data": {"items": [], "total": 0}}


@router.post("/strategy/combos")
async def strategy_combo_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """创建策略组合"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        members = data.get("members", [])
        db_manager.execute(text("""
            INSERT INTO strategy_combos (user_id, name, member_count, member_ids,
                   fusion_rule, status, created_at)
            VALUES (:uid, :name, :cnt, :members, :rule, 'ready', datetime('now'))
        """), {
            "uid": current_user.get("user_id", "admin"),
            "name": data.get("name", ""),
            "cnt": len(members),
            "members": ",".join(str(m) for m in members) if members else "",
            "rule": data.get("fusion_rule", "vote")
        })
        return {"code": 0, "message": "组合创建成功"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.delete("/strategy/combos/{combo_id}")
async def strategy_combo_delete(combo_id: int, current_user: dict = Depends(get_current_user)):
    """删除策略组合"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("DELETE FROM strategy_combos WHERE id = :id"), {"id": combo_id})
        return {"code": 0, "message": "组合已删除"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.get("/strategy/instances")
async def strategy_instances_list(
    page: int = Query(1),
    page_size: int = Query(20),
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取策略实例列表"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        conditions = []
        params = {"uid": current_user.get("user_id", "admin"),
                   "limit": page_size, "offset": (page - 1) * page_size}
        if status:
            conditions.append("status = :status")
            params["status"] = status
        where_clause = "WHERE user_id = :uid" + (" AND " + " AND ".join(conditions) if conditions else "")
        rows = db_manager.fetch_all(text(f"""
            SELECT id, name, scope_mode, strategy_name, status, last_signal,
                   pnl, description, created_at
            FROM strategy_instances {where_clause}
            ORDER BY created_at DESC LIMIT :limit OFFSET :offset
        """), params)
        items = [dict(r) for r in rows] if rows else []
        total = len(items)
        return {"code": 0, "data": {"items": items, "total": total}}
    except Exception:
        return {"code": 0, "data": {"items": [], "total": 0}}


@router.post("/strategy/instances")
async def strategy_instance_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """创建策略实例"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("""
            INSERT INTO strategy_instances (user_id, name, scope_mode, strategy_name,
                   strategy_id, description, status, last_signal, pnl, created_at)
            VALUES (:uid, :name, :scope_mode, :strategy_name, :strategy_id,
                    :description, 'ready', '--', 0, datetime('now'))
        """), {
            "uid": current_user.get("user_id", "admin"),
            "name": data.get("name", ""),
            "scope_mode": data.get("scope_mode", "single"),
            "strategy_name": data.get("strategy_name", ""),
            "strategy_id": data.get("strategy_id"),
            "description": data.get("description", "")
        })
        return {"code": 0, "message": "策略实例创建成功"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.put("/strategy/instances/{instance_id}")
async def strategy_instance_update(
    instance_id: int, data: dict,
    current_user: dict = Depends(get_current_user)
):
    """更新策略实例"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        updates = []
        params = {"id": instance_id}
        for field in ["name", "description", "scope_mode"]:
            if field in data and data[field] is not None:
                updates.append(f"{field} = :{field}")
                params[field] = data[field]
        if updates:
            updates.append("updated_at = datetime('now')")
            db_manager.execute(text(
                f"UPDATE strategy_instances SET {', '.join(updates)} WHERE id = :id"
            ), params)
        return {"code": 0, "message": "更新成功"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.delete("/strategy/instances/{instance_id}")
async def strategy_instance_delete(instance_id: int, current_user: dict = Depends(get_current_user)):
    """删除策略实例"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("DELETE FROM strategy_instances WHERE id = :id"), {"id": instance_id})
        return {"code": 0, "message": "实例已删除"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# AI 模型管理
# ============================================================
# 注意：Kronos 是内嵌预测模型，属于内部功能模块（类似K线预测方法），
# 不需要心跳检查。此处仅管理外部 AI 模型（DeepSeek、OpenAI 等）。


@router.get("/ai/models/external")
async def ai_external_models(current_user: dict = Depends(get_current_user)):
    """获取外部AI模型配置列表"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        rows = db_manager.fetch_all(text("""
            SELECT id, name, provider, base_url, connected, token_used, token_limit,
                   model_id, created_at
            FROM ai_models WHERE user_id = :uid
            ORDER BY created_at DESC
        """), {"uid": current_user.get("user_id", "admin")})
        items = [dict(r) for r in rows] if rows else []
        return {"code": 0, "data": {"items": items, "total": len(items)}}
    except Exception:
        return {"code": 0, "data": {"items": [], "total": 0}}


@router.post("/ai/models/external")
async def ai_external_model_create(
    data: dict, current_user: dict = Depends(get_current_user)
):
    """添加外部AI模型"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("""
            INSERT INTO ai_models (user_id, name, provider, base_url, api_key,
                   model_id, token_limit, token_used, connected, created_at)
            VALUES (:uid, :name, :provider, :base_url, :api_key, :model_id,
                    :token_limit, 0, 0, datetime('now'))
        """), {
            "uid": current_user.get("user_id", "admin"),
            "name": data.get("name", ""),
            "provider": data.get("provider", ""),
            "base_url": data.get("base_url", ""),
            "api_key": data.get("api_key", ""),
            "model_id": data.get("model_id", ""),
            "token_limit": data.get("token_limit", 500000)
        })
        return {"code": 0, "message": "模型添加成功"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


@router.delete("/ai/models/external/{model_id}")
async def ai_external_model_delete(model_id: int, current_user: dict = Depends(get_current_user)):
    """删除外部AI模型"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    try:
        db_manager.execute(text("DELETE FROM ai_models WHERE id = :id"), {"id": model_id})
        return {"code": 0, "message": "模型已删除"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# WebSocket (行情推送)
# ============================================================
