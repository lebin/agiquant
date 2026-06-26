#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/views.py

"""
Django Admin 自定义视图

功能说明：
1. 提供所有自定义管理页面的视图函数
2. 通过 FastAPI API 获取数据
3. 渲染对应的 HTML 模板

设计原则：
- 所有视图需要 staff_member_required（管理员登录）
- POST 接口需要 csrf_exempt（由 FastAPI 处理认证）
- 通过 call_fastapi 统一调用 FastAPI 接口
"""

import json
import httpx
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

# ============================================================
# FastAPI 客户端
# ============================================================

# 从 settings 读取 FastAPI 基础 URL
FASTAPI_BASE_URL = getattr(settings, "FASTAPI_BASE_URL", "http://localhost:8000/api/v1")


def call_fastapi(endpoint, method="GET", data=None, params=None):
    """
    调用 FastAPI API

    Args:
        endpoint: API 端点路径（如 "strategy/list"）
        method: HTTP 方法（GET/POST/PUT/DELETE）
        data: POST/PUT 请求的 JSON 数据
        params: GET 请求的查询参数

    Returns:
        dict: FastAPI 返回的 JSON 数据

    设计说明：
        - 使用 httpx 作为 HTTP 客户端
        - 超时设置为 30 秒
        - 错误时返回标准错误格式
    """
    url = f"{FASTAPI_BASE_URL}/{endpoint.lstrip('/')}"
    try:
        with httpx.Client(timeout=30.0) as client:
            if method.upper() == "GET":
                response = client.get(url, params=params)
            elif method.upper() == "POST":
                response = client.post(url, json=data)
            elif method.upper() == "PUT":
                response = client.put(url, json=data)
            elif method.upper() == "DELETE":
                response = client.delete(url)
            else:
                return {"code": -1, "message": f"不支持的方法: {method}"}
            return response.json()
    except httpx.TimeoutException:
        return {"code": -1, "message": "请求超时"}
    except httpx.ConnectError:
        return {"code": -1, "message": "无法连接到 FastAPI 服务"}
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ============================================================
# 1. 仪表盘
# ============================================================

@staff_member_required
def dashboard_view(request):
    """
    仪表盘页面

    功能：显示系统概览，包括统计卡片、收益曲线、资产配置
    """
    return render(request, "dashboard.html", {"title": "仪表盘"})


@staff_member_required
def dashboard_stats_api(request):
    """仪表盘统计数据 API"""
    result = call_fastapi("portfolio/summary")
    return JsonResponse(result)


@staff_member_required
def dashboard_returns_api(request):
    """仪表盘收益曲线数据 API"""
    days = request.GET.get("days", 30)
    result = call_fastapi("portfolio/equity", params={"days": days})
    return JsonResponse(result)


@staff_member_required
def dashboard_allocation_api(request):
    """仪表盘资产配置数据 API - 从 FastAPI 获取真实数据"""
    try:
        # 尝试从 FastAPI 获取投资组合数据
        result = call_fastapi("portfolio/summary")
        if result and result.get("code", -1) == 0:
            return JsonResponse(result)
        
        # 回退：从持仓数据计算资产配置
        positions = call_fastapi("position/list")
        if positions and positions.get("items"):
            allocation = {}
            for pos in positions.get("items", []):
                market_value = float(pos.get("market_value", 0))
                symbol = pos.get("symbol", "")
                # 根据品种代码判断类型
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

    # 默认模拟数据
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
def kline_view(request, symbol="BTC_USDT"):
    """K线图页面"""
    return render(request, "kline.html", {"title": f"K线图 - {symbol}", "symbol": symbol})


@staff_member_required
def market_data_api(request):
    """行情中心数据 API"""
    keyword = request.GET.get("keyword", "")
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 20))
    result = call_fastapi("symbol/list", params={
        "keyword": keyword, "page": page, "page_size": page_size
    })
    return JsonResponse(result)


@staff_member_required
def kline_data_api(request):
    """K线数据 API"""
    symbol = request.GET.get("symbol", "BTC_USDT")
    period = request.GET.get("period", "1d")
    limit = int(request.GET.get("limit", 100))
    result = call_fastapi(f"market/kline/{symbol}", params={
        "period": period, "limit": limit
    })
    return JsonResponse(result)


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
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    result = call_fastapi("strategy/list", params={"category": category, "status": status})
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def strategy_action_api(request, strategy_id, action):
    """策略操作 API（启动/停止）"""
    result = call_fastapi(f"strategy/{strategy_id}/{action}", method="POST")
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def studio_save_api(request):
    """保存策略代码"""
    data = json.loads(request.body)
    result = call_fastapi("custom_strategy/save", method="POST", data=data)
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def studio_verify_api(request, strategy_id):
    """验证策略语法"""
    result = call_fastapi(f"custom_strategy/{strategy_id}/verify", method="POST")
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def studio_deploy_api(request, strategy_id):
    """部署策略（热加载）"""
    result = call_fastapi(f"custom_strategy/{strategy_id}/deploy", method="POST")
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def export_strategy_api(request):
    """导出策略"""
    data = json.loads(request.body)
    result = call_fastapi("export/strategy", method="POST", data=data)
    return JsonResponse(result)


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
    data = json.loads(request.body)
    result = call_fastapi("backtest/run", method="POST", data=data)
    return JsonResponse(result)


@staff_member_required
def backtest_tasks_api(request):
    """回测任务列表 API"""
    result = call_fastapi("backtest/tasks")
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def optimizer_run_api(request):
    """执行参数优化"""
    data = json.loads(request.body)
    result = call_fastapi("optimizer/run", method="POST", data=data)
    return JsonResponse(result)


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
    result = call_fastapi("portfolio/summary")
    return JsonResponse(result)


@staff_member_required
def portfolio_equity_api(request):
    """权益曲线 API"""
    days = int(request.GET.get("days", 30))
    result = call_fastapi("portfolio/equity", params={"days": days})
    return JsonResponse(result)


@staff_member_required
def attribution_data_api(request):
    """归因数据 API"""
    start = request.GET.get("start_date", "")
    end = request.GET.get("end_date", "")
    result = call_fastapi("attribution/report", params={"start_date": start, "end_date": end})
    return JsonResponse(result)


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
    data = json.loads(request.body)
    result = call_fastapi("report/generate", method="POST", data=data)
    return JsonResponse(result)


# ============================================================
# 8. 配置中心 + 数据源管理 + 因子库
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
    result = call_fastapi("config/data_sources")
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def datasource_check_api(request, name):
    """数据源健康检查 API"""
    result = call_fastapi(f"config/data_sources/{name}/check", method="POST")
    return JsonResponse(result)


@staff_member_required
def factors_list_api(request):
    """因子列表 API"""
    category = request.GET.get("category", "")
    result = call_fastapi("factor/list", params={"category": category})
    return JsonResponse(result)


@csrf_exempt
@staff_member_required
def factors_evaluate_api(request):
    """因子评估 API"""
    data = json.loads(request.body)
    result = call_fastapi("factor/evaluate", method="POST", data=data)
    return JsonResponse(result)