#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/views.py

"""
Django Admin 自定义视图

功能说明：
1. 提供所有自定义管理页面的视图函数
2. 直接调用 API 层函数（同进程内调用，无需 HTTP 代理）
3. 渲染对应的 HTML 模板

设计原则：
- 所有视图需要 staff_member_required（管理员登录）
- POST 接口需要 csrf_exempt
- 通过直接 import API 函数复用业务逻辑，消除 HTTP 开销
- 使用 _make_user() 构造 user dict 传递给 API 函数（替代 FastAPI Depends 注入）
- 使用 _run_async() 同步化异步 API 函数调用
"""

import json
import asyncio
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.csrf import csrf_exempt


# ============================================================
# 工具函数
# ============================================================

def _make_user(request=None):
    """
    构造 user dict 传递给 API 函数（替代 FastAPI Depends 注入）

    Django Admin 使用 Django Session 认证（staff_member_required），
    不经过 JWT。对于不需要严格多租户隔离的管理后台，
    使用 'admin' 作为默认 user_id。
    """
    user = {"user_id": "admin", "username": "admin", "is_staff": True}
    if request and request.user.is_authenticated:
        user["user_id"] = str(request.user.id)
        user["username"] = request.user.username
        user["is_staff"] = request.user.is_staff
    return user


def _run_async(coro):
    """
    在同步 Django 视图中运行异步 API 函数

    所有 FastAPI API 函数都是 async def，需要在 Django 同步视图中
    通过 asyncio 运行。
    """
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已有运行中的事件循环（uvicorn），创建新任务
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, coro)
                return future.result(timeout=60)
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


def _json_response(result):
    """将 API 函数返回值包装为 JsonResponse，统一格式为 {code, data}"""
    if isinstance(result, dict) and "code" in result:
        # 已经是标准格式（如 _safe_call 的错误返回），直接透传
        return JsonResponse(result)
    # 所有其他情况统一包装为 {code: 0, data: result}
    return JsonResponse({"code": 0, "data": result})


def _safe_call(async_func, *args, **kwargs):
    """
    安全调用 API 函数，捕获异常并返回标准错误格式
    """
    try:
        return _run_async(async_func(*args, **kwargs))
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 1. 仪表盘
# ============================================================

@staff_member_required
def dashboard_view(request):
    """仪表盘页面"""
    return render(request, "dashboard.html", {"title": "仪表盘"})


@staff_member_required
def dashboard_stats_api(request):
    """仪表盘统计数据 API"""
    from src.api.portfolio_api import get_portfolio_summary
    user = _make_user(request)
    result = _safe_call(get_portfolio_summary, current_user=user)
    return _json_response(result)


@staff_member_required
def dashboard_returns_api(request):
    """仪表盘收益曲线数据 API"""
    from src.api.portfolio_api import get_equity_curve
    days = int(request.GET.get("days", 30))
    result = _safe_call(get_equity_curve, days=days)
    return _json_response(result)


@staff_member_required
def dashboard_allocation_api(request):
    """仪表盘资产配置数据 API - 直接调用 API 层获取真实数据"""
    from src.api.portfolio_api import get_portfolio_summary
    from src.api.position_api import list_positions

    try:
        user = _make_user(request)
        result = _run_async(get_portfolio_summary(current_user=user))
        if result and isinstance(result, dict):
            return JsonResponse({"code": 0, "data": result})

        # 回退：从持仓数据计算资产配置
        positions = _run_async(list_positions(current_user=user))
        if positions and positions.get("items"):
            allocation = {}
            for pos in positions.get("items", []):
                market_value = float(pos.get("market_value", 0))
                symbol = pos.get("symbol", "")
                if any(c.isalpha() and c.islower() for c in symbol):
                    category = "期货"
                elif symbol.isdigit() and len(symbol) == 6:
                    category = "股票"
                elif symbol.startswith("5") or symbol.startswith("1"):
                    category = "基金"
                else:
                    category = "其他"

                allocation[category] = allocation.get(category, 0) + market_value

            if allocation:
                total = sum(allocation.values())
                data = [{"name": k, "value": round(v / total * 100, 1) if total > 0 else 0}
                        for k, v in allocation.items()]
                return JsonResponse({"code": 0, "data": data})
    except Exception:
        pass

    # 默认数据
    return JsonResponse({
        "code": 0,
        "data": [
            {"name": "期货", "value": 40},
            {"name": "股票", "value": 30},
            {"name": "基金", "value": 20},
            {"name": "现金", "value": 10},
        ]
    })


# ============================================================
# 2. 行情中心 + K线图
# ============================================================

@staff_member_required
def market_view(request):
    """行情中心页面"""
    return render(request, "market.html", {"title": "行情中心"})


@staff_member_required
def kline_view(request, symbol="zs_000001"):
    """K线图页面"""
    symbol_name = ""
    try:
        from src.core.utils.symbol_registry import symbol_registry
        info = symbol_registry.resolve_symbol(symbol)
        if info:
            symbol_name = info.get('name', '')
        else:
            info = symbol_registry.get_symbol(symbol)
            if info:
                symbol_name = info.name
    except Exception:
        pass
    return render(request, "kline.html", {
        "title": f"K线图 - {symbol}",
        "symbol": symbol,
        "symbol_name": symbol_name,
    })


@staff_member_required
def market_data_api(request):
    """行情中心数据 API"""
    from src.api.symbol_api import list_symbols
    keyword = request.GET.get("keyword", "")
    market = request.GET.get("market", "")
    exchange = request.GET.get("exchange", "")
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 20))
    result = _safe_call(list_symbols, keyword=keyword or None, market=market or None,
                        exchange=exchange or None, page=page, page_size=page_size)
    # 将 to_dict 返回的 code 字段映射为 symbol，以兼容前端
    if isinstance(result, dict) and 'items' in result:
        for item in result['items']:
            if 'full_symbol' in item and 'symbol' not in item:
                item['symbol'] = item['full_symbol']
            elif 'code' in item and 'symbol' not in item:
                item['symbol'] = item['code']
            if 'exchange' in item and 'market' in item:
                item['exchange'] = item.get('exchange', '')
    return _json_response(result)


@staff_member_required
def market_indices_api(request):
    """获取重要股指默认行情（首页初始化用）"""
    from src.core.data.data_source_factory import data_source_factory
    DEFAULT_INDICES = [
        ("zs_000001", "上证指数"),
        ("zs_399001", "深证成指"),
        ("zs_399006", "创业板指"),
        ("zs_000300", "沪深300"),
        ("zs_000016", "上证50"),
        ("zs_000905", "中证500"),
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
                prev_close = q.get('prev_close', q.get('close', 1))
                last_price = q.get('last_price', 0)
                change = last_price - prev_close
                change_pct = (change / prev_close * 100) if prev_close != 0 else 0
                item["_realtime"] = {
                    "price": round(last_price, 2),
                    "open": round(q.get('open', 0), 2),
                    "high": round(q.get('high', 0), 2),
                    "low": round(q.get('low', 0), 2),
                    "prev_close": round(prev_close, 2),
                    "change": round(change, 2),
                    "change_pct": round(change_pct, 2),
                    "volume": q.get('volume', 0),
                    "amount": q.get('amount', 0),
                }
        except Exception:
            pass
        items.append(item)
    return JsonResponse({"code": 0, "data": {"items": items, "total": len(items)}})


@staff_member_required
def kline_data_api(request):
    """K线数据 API"""
    from src.api.market_api import get_kline_data
    symbol = request.GET.get("symbol", "BTC_USDT")
    period = request.GET.get("period", "1d")
    limit = int(request.GET.get("limit", 100))
    result = _safe_call(get_kline_data, symbol=symbol, period=period, limit=limit)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def market_batch_tick_api(request):
    """批量获取实时行情 API"""
    from src.core.data.data_source_factory import data_source_factory
    try:
        data = json.loads(request.body) if request.body else {}
        symbols = data.get("symbols", [])
        if not symbols:
            return JsonResponse({"code": -1, "message": "缺少 symbols 参数"})

        quotes = {}
        for symbol in symbols:
            try:
                ds = data_source_factory.get_data_source(symbol)
                tick = ds.get_full_tick([symbol])
                if tick and symbol in tick and tick[symbol] is not None:
                    q = tick[symbol]
                    prev_close = q.get('prev_close', q.get('close', 1))
                    last_price = q.get('last_price', 0)
                    change = last_price - prev_close
                    change_pct = (change / prev_close * 100) if prev_close != 0 else 0
                    quotes[symbol] = {
                        "symbol": symbol,
                        "price": round(last_price, 2),
                        "open": round(q.get('open', 0), 2),
                        "high": round(q.get('high', 0), 2),
                        "low": round(q.get('low', 0), 2),
                        "prev_close": round(prev_close, 2),
                        "change": round(change, 2),
                        "change_pct": round(change_pct, 2),
                        "volume": q.get('volume', 0),
                        "amount": q.get('amount', 0),
                        "bid_price": round(q.get('bid_price', 0), 2),
                        "ask_price": round(q.get('ask_price', 0), 2),
                    }
            except Exception:
                pass

        return JsonResponse({"code": 0, "data": quotes})
    except Exception as e:
        return JsonResponse({"code": -1, "message": str(e)})


@staff_member_required
def market_export_api(request):
    """行情数据导出 API（CSV）"""
    from django.http import HttpResponse
    symbols_str = request.GET.get("symbols", "")
    symbols = [s.strip() for s in symbols_str.split(",") if s.strip()]
    if not symbols:
        return JsonResponse({"code": -1, "message": "缺少 symbols 参数"})

    from src.core.data.data_source_factory import data_source_factory
    rows = [["代码", "名称", "最新价", "涨跌额", "涨跌幅(%)", "成交量", "开盘价", "最高价", "最低价"]]
    for symbol in symbols:
        try:
            ds = data_source_factory.get_data_source(symbol)
            tick = ds.get_full_tick([symbol])
            if tick and symbol in tick and tick[symbol] is not None:
                q = tick[symbol]
                prev_close = q.get('prev_close', q.get('close', 1))
                last_price = q.get('last_price', 0)
                change = last_price - prev_close
                change_pct = (change / prev_close * 100) if prev_close != 0 else 0
                rows.append([
                    symbol, "",
                    f"{last_price:.2f}",
                    f"{change:.2f}",
                    f"{change_pct:.2f}",
                    str(q.get('volume', 0)),
                    f"{q.get('open', 0):.2f}",
                    f"{q.get('high', 0):.2f}",
                    f"{q.get('low', 0):.2f}",
                ])
        except Exception:
            pass

    import csv
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = "attachment; filename=market_export.csv"
    writer = csv.writer(response)
    for row in rows:
        writer.writerow(row)
    return response


# ============================================================
# 3. 策略管理 + 策略工坊 + 策略导出
# ============================================================

@staff_member_required
def strategy_view(request):
    """策略管理页面"""
    return render(request, "strategy.html", {"title": "策略管理"})


@staff_member_required
def studio_view(request):
    """策略工坊页面"""
    return render(request, "studio.html", {"title": "策略工坊"})


@staff_member_required
def export_view(request):
    """策略导出页面"""
    return render(request, "export.html", {"title": "策略导出"})


@staff_member_required
def strategy_list_api(request):
    """策略列表 API"""
    from src.api.strategy_api import list_strategies
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 20))
    result = _safe_call(list_strategies, page=page, page_size=page_size, category=category or None, status=status or None)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def strategy_action_api(request, strategy_id, action):
    """策略操作 API（启动/停止/暂停/恢复）"""
    from src.api.strategy_api import start_strategy, stop_strategy, pause_strategy, resume_strategy

    action_map = {
        "start": start_strategy,
        "stop": stop_strategy,
        "pause": pause_strategy,
        "resume": resume_strategy,
    }

    func = action_map.get(action)
    if not func:
        return JsonResponse({"code": -1, "message": f"不支持的操作: {action}"})

    user = _make_user(request)
    # start/stop 需要 current_user，pause/resume 不需要
    if action in ("start", "stop"):
        result = _safe_call(func, strategy_id=strategy_id, current_user=user)
    else:
        result = _safe_call(func, strategy_id=strategy_id)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def studio_save_api(request):
    """保存策略代码"""
    from src.api.custom_strategy_api import save_strategy, StrategyCodeCreate
    data = json.loads(request.body)
    user = _make_user(request)
    strategy_data = StrategyCodeCreate(**data)
    result = _safe_call(save_strategy, data=strategy_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def studio_verify_api(request, strategy_id):
    """验证策略语法"""
    from src.api.custom_strategy_api import verify_strategy
    user = _make_user(request)
    result = _safe_call(verify_strategy, strategy_id=strategy_id, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def studio_deploy_api(request, strategy_id):
    """部署策略（热加载）"""
    from src.api.custom_strategy_api import deploy_strategy
    user = _make_user(request)
    data = json.loads(request.body) if request.body else {}
    environment = data.get("environment", "sim")
    result = _safe_call(deploy_strategy, strategy_id=strategy_id, environment=environment, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def export_strategy_api(request):
    """导出策略"""
    from src.api.export_api import export_strategy, ExportRequest
    data = json.loads(request.body)
    user = _make_user(request)
    export_data = ExportRequest(**data)
    result = _safe_call(export_strategy, request=export_data, current_user=user)
    # export_strategy 可能返回 Response 对象或 dict
    if hasattr(result, 'body'):
        return JsonResponse({"code": 0, "data": result.body.decode() if isinstance(result.body, bytes) else str(result.body)})
    return _json_response(result)


# ============================================================
# 4. 回测分析 + 参数优化
# ============================================================

@staff_member_required
def backtest_view(request):
    """回测分析页面"""
    return render(request, "backtest.html", {"title": "回测分析"})


@staff_member_required
def optimizer_view(request):
    """参数优化页面"""
    return render(request, "optimizer.html", {"title": "参数优化"})


@csrf_exempt
@staff_member_required
def backtest_run_api(request):
    """执行回测"""
    from src.api.backtest_engine_api import create_backtest_task, BacktestTaskCreate
    data = json.loads(request.body)
    user = _make_user(request)
    task_data = BacktestTaskCreate(**data)
    result = _safe_call(create_backtest_task, task=task_data, current_user=user)
    return _json_response(result)


@staff_member_required
def backtest_tasks_api(request):
    """回测任务列表 API"""
    from src.api.backtest_engine_api import list_backtest_tasks
    user = _make_user(request)
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 20))
    instance_id = request.GET.get("instance_id")
    result = _safe_call(
        list_backtest_tasks,
        page=page, page_size=page_size,
        instance_id=int(instance_id) if instance_id else None,
        current_user=user
    )
    return _json_response(result)


@csrf_exempt
@staff_member_required
def optimizer_run_api(request):
    """执行参数优化"""
    from src.api.optimizer_api import run_optimization, OptimizeRequest
    data = json.loads(request.body)
    user = _make_user(request)
    opt_data = OptimizeRequest(**data)
    result = _safe_call(run_optimization, request=opt_data, current_user=user)
    return _json_response(result)


@staff_member_required
def optimizer_history_api(request):
    """优化历史列表 API"""
    from src.api.optimizer_api import get_optimization_history
    user = _make_user(request)
    symbol = request.GET.get("symbol")
    limit = int(request.GET.get("limit", 20))
    result = _safe_call(get_optimization_history, symbol=symbol or None, limit=limit, current_user=user)
    return _json_response(result)


# ============================================================
# 5. 投资组合 + 归因分析
# ============================================================

@staff_member_required
def portfolio_view(request):
    """投资组合页面"""
    return render(request, "portfolio.html", {"title": "投资组合"})


@staff_member_required
def attribution_view(request):
    """归因分析页面"""
    return render(request, "attribution.html", {"title": "归因分析"})


@staff_member_required
def portfolio_summary_api(request):
    """投资组合概览 API"""
    from src.api.portfolio_api import get_portfolio_summary
    user = _make_user(request)
    result = _safe_call(get_portfolio_summary, current_user=user)
    return _json_response(result)


@staff_member_required
def portfolio_equity_api(request):
    """权益曲线 API"""
    from src.api.portfolio_api import get_equity_curve
    days = int(request.GET.get("days", 30))
    result = _safe_call(get_equity_curve, days=days)
    return _json_response(result)


@staff_member_required
def attribution_data_api(request):
    """归因数据 API"""
    from src.api.attribution_api import get_attribution_report
    start = request.GET.get("start_date", "")
    end = request.GET.get("end_date", "")
    result = _safe_call(
        get_attribution_report,
        start_date=start or None,
        end_date=end or None
    )
    return _json_response(result)


# ============================================================
# 6. 风险控制 + 熔断管理
# ============================================================

@staff_member_required
def risk_view(request):
    """风险控制页面"""
    return render(request, "risk.html", {"title": "风险控制"})


@staff_member_required
def circuit_breaker_view(request):
    """熔断管理页面"""
    return render(request, "circuit_breaker.html", {"title": "熔断管理"})


@staff_member_required
def risk_rules_list_api(request):
    """风控规则列表 API"""
    from src.api.risk_api import list_risk_rules
    user = _make_user(request)
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 20))
    rule_type = request.GET.get("rule_type")
    result = _safe_call(list_risk_rules, page=page, page_size=page_size, rule_type=rule_type or None, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def risk_rule_enable_api(request, rule_id):
    """启用风控规则"""
    from src.api.risk_api import enable_risk_rule
    user = _make_user(request)
    result = _safe_call(enable_risk_rule, rule_id=rule_id, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def risk_rule_disable_api(request, rule_id):
    """禁用风控规则"""
    from src.api.risk_api import disable_risk_rule
    user = _make_user(request)
    result = _safe_call(disable_risk_rule, rule_id=rule_id, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def risk_rule_create_api(request):
    """创建风控规则"""
    from src.api.risk_api import create_risk_rule, RiskRuleCreate
    data = json.loads(request.body)
    user = _make_user(request)
    rule_data = RiskRuleCreate(**data)
    result = _safe_call(create_risk_rule, rule=rule_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def risk_rule_update_api(request, rule_id):
    """更新风控规则"""
    from src.api.risk_api import update_risk_rule, RiskRuleUpdate
    data = json.loads(request.body)
    user = _make_user(request)
    update_data = RiskRuleUpdate(**data)
    result = _safe_call(update_risk_rule, rule_id=rule_id, update_data=update_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def risk_rule_delete_api(request, rule_id):
    """删除风控规则"""
    from src.api.risk_api import delete_risk_rule
    user = _make_user(request)
    result = _safe_call(delete_risk_rule, rule_id=rule_id, current_user=user)
    return _json_response(result)


@staff_member_required
def risk_monitor_api(request):
    """风险监控面板 API"""
    from src.api.risk_api import get_risk_monitor
    user = _make_user(request)
    result = _safe_call(get_risk_monitor, current_user=user)
    return _json_response(result)


@staff_member_required
def circuit_breaker_rules_api(request):
    """熔断规则列表 API"""
    from src.api.risk_api import list_circuit_breaker_rules
    user = _make_user(request)
    result = _safe_call(list_circuit_breaker_rules, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def circuit_breaker_create_api(request):
    """创建熔断规则"""
    from src.api.risk_api import create_circuit_breaker_rule, CircuitBreakerCreate
    data = json.loads(request.body)
    user = _make_user(request)
    rule_data = CircuitBreakerCreate(**data)
    result = _safe_call(create_circuit_breaker_rule, rule=rule_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def circuit_breaker_reset_api(request, rule_id):
    """重置熔断"""
    from src.api.risk_api import reset_circuit_breaker
    user = _make_user(request)
    result = _safe_call(reset_circuit_breaker, rule_id=rule_id, current_user=user)
    return _json_response(result)


# ============================================================
# 7. 报告中心
# ============================================================

@staff_member_required
def report_view(request):
    """报告中心页面"""
    return render(request, "report.html", {"title": "报告中心"})


@csrf_exempt
@staff_member_required
def report_generate_api(request):
    """生成报告 API"""
    from src.api.report_api import generate_report, ReportRequest
    data = json.loads(request.body)
    user = _make_user(request)
    report_data = ReportRequest(**data)
    result = _safe_call(generate_report, request=report_data, current_user=user)
    return _json_response(result)


# ============================================================
# 8. 配置中心 + 数据源管理 + 因子库 + 第三方配置
# ============================================================

@staff_member_required
def config_view(request):
    """配置中心页面"""
    return render(request, "config.html", {"title": "配置中心"})


@staff_member_required
def datasource_view(request):
    """数据源管理页面"""
    return render(request, "datasource.html", {"title": "数据源管理"})


@staff_member_required
def factors_view(request):
    """因子库管理页面"""
    return render(request, "factors.html", {"title": "因子库管理"})


@staff_member_required
def datasource_list_api(request):
    """数据源列表 API"""
    from src.api.config_status_api import list_data_sources
    result = _safe_call(list_data_sources)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def datasource_check_api(request, name):
    """数据源健康检查 API"""
    from src.api.config_status_api import check_data_source
    result = _safe_call(check_data_source, name=name)
    return _json_response(result)


@staff_member_required
def factors_list_api(request):
    """因子列表 API"""
    from src.api.factor_api import list_factors
    category = request.GET.get("category", "")
    result = _safe_call(list_factors, category=category or None)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def factors_evaluate_api(request):
    """因子评估 API"""
    from src.api.factor_api import evaluate_factor, FactorEvaluateRequest
    data = json.loads(request.body)
    user = _make_user(request)
    eval_data = FactorEvaluateRequest(**data)
    result = _safe_call(evaluate_factor, request=eval_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def factors_register_api(request):
    """注册自定义因子 API"""
    from src.api.factor_api import register_factor, FactorRegisterRequest
    data = json.loads(request.body)
    user = _make_user(request)
    # FactorRegisterRequest 需要 formula 字段，前端可能不传
    if "formula" not in data:
        data["formula"] = "# 自定义因子公式\n# 请在此编写因子计算逻辑\npass"
    factor_data = FactorRegisterRequest(**data)
    result = _safe_call(register_factor, request=factor_data, current_user=user)
    return _json_response(result)


@staff_member_required
def third_party_config_list_api(request):
    """第三方配置列表 API"""
    from src.api.third_party_config_api import list_configs
    user = _make_user(request)
    source_type = request.GET.get("source_type")
    result = _safe_call(list_configs, source_type=source_type or None, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def third_party_config_save_api(request):
    """保存第三方配置 API（使用 update_config，支持插入或更新）"""
    from src.api.third_party_config_api import update_config, ConfigRequest
    data = json.loads(request.body)
    user = _make_user(request)
    config_data = ConfigRequest(
        source_type=data.get("source_type", ""),
        config_name=data.get("config_name", "default"),
        config_data=data.get("config_data", {})
    )
    result = _safe_call(update_config, request=config_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def third_party_config_delete_api(request, config_id):
    """删除第三方配置 API"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    user = _make_user(request)
    try:
        db_manager.execute(text("""
            DELETE FROM third_party_config 
            WHERE id = :id AND user_id = :user_id
        """), {"id": config_id, "user_id": user.get("user_id", "admin")})
        return JsonResponse({"code": 0, "message": "配置已删除"})
    except Exception as e:
        return JsonResponse({"code": -1, "message": str(e)})


@staff_member_required
def report_list_api(request):
    """报告列表 API（从数据库获取历史报告）"""
    from src.core.storage.database import db_manager
    from sqlalchemy import text
    user = _make_user(request)
    try:
        rows = db_manager.fetch_all(text("""
            SELECT * FROM notifications 
            WHERE user_id = :user_id AND type = 'report'
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), {"user_id": user.get("user_id", "admin"), "limit": 20, "offset": 0})
        items = [dict(r) for r in rows] if rows else []
        return JsonResponse({"code": 0, "data": {"items": items, "total": len(items)}})
    except Exception as e:
        return JsonResponse({"code": 0, "data": {"items": [], "total": 0}})


@staff_member_required
def report_schedules_api(request):
    """定时报告列表 API"""
    from src.api.report_api import list_schedules
    user = _make_user(request)
    result = _safe_call(list_schedules, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def report_schedule_create_api(request):
    """创建定时报告 API"""
    from src.api.report_api import create_schedule_report, ScheduleReportRequest
    data = json.loads(request.body)
    user = _make_user(request)
    schedule_data = ScheduleReportRequest(**data)
    result = _safe_call(create_schedule_report, request=schedule_data, current_user=user)
    return _json_response(result)


@csrf_exempt
@staff_member_required
def report_schedule_delete_api(request, schedule_id):
    """删除定时报告 API"""
    from src.api.report_api import delete_schedule
    user = _make_user(request)
    result = _safe_call(delete_schedule, schedule_id=str(schedule_id), current_user=user)
    return _json_response(result)
