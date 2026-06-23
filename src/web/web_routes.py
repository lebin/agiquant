#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/web/web_routes.py

"""
Web 控制台页面路由

功能：
1. 仪表盘
2. 持仓管理
3. 策略管理
4. 回测
5. 回测对比
6. 参数优化
7. 归因分析
8. 配置管理
9. 费用计算
10. 代码规范
11. 账户管理
12. 第三方配置

设计原则：
- 使用 Jinja2 模板渲染
- 所有页面继承 base.html
- 支持移动端适配

"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# 模板目录
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

if not TEMPLATE_DIR.exists():
    logger.error(f"❌ 模板目录不存在: {TEMPLATE_DIR}")
    raise FileNotFoundError(f"模板目录不存在: {TEMPLATE_DIR}")

logger.info(f"✅ 模板目录: {TEMPLATE_DIR}")

# 直接创建 Jinja2 环境（不使用 Starlette 的 Jinja2Templates）
env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(['html', 'xml']),
)


def render_template(template_name: str, context: dict) -> str:
    """渲染模板"""
    try:
        template = env.get_template(template_name)
        return template.render(**context)
    except Exception as e:
        logger.error(f"❌ 渲染模板失败 {template_name}: {e}")
        raise


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """仪表盘"""
    try:
        content = render_template("dashboard.html", {"request": request})
        return HTMLResponse(content=content)
    except Exception as e:
        logger.error(f"❌ 渲染仪表盘失败: {e}")
        import traceback
        traceback.print_exc()
        return HTMLResponse(content=f"<h1>模板渲染错误</h1><pre>{e}</pre>", status_code=500)


@router.get("/positions", response_class=HTMLResponse)
async def positions(request: Request):
    """持仓管理"""
    content = render_template("positions.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/strategy", response_class=HTMLResponse)
async def strategy(request: Request):
    """策略管理"""
    content = render_template("strategy.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/backtest", response_class=HTMLResponse)
async def backtest(request: Request):
    """回测"""
    content = render_template("backtest.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/compare", response_class=HTMLResponse)
async def compare(request: Request):
    """回测对比"""
    content = render_template("compare.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/optimize", response_class=HTMLResponse)
async def optimize(request: Request):
    """参数优化"""
    content = render_template("optimize.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/attribution", response_class=HTMLResponse)
async def attribution(request: Request):
    """归因分析"""
    content = render_template("attribution.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/report", response_class=HTMLResponse)
async def report(request: Request):
    """报告生成"""
    content = render_template("report.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/config", response_class=HTMLResponse)
async def config_page(request: Request):
    """配置管理"""
    content = render_template("config.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/fee", response_class=HTMLResponse)
async def fee(request: Request):
    """费用计算"""
    content = render_template("fee_calculator.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/symbols", response_class=HTMLResponse)
async def symbols(request: Request):
    """代码规范"""
    content = render_template("symbols.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/accounts", response_class=HTMLResponse)
async def accounts(request: Request):
    """账户管理"""
    content = render_template("accounts.html", {"request": request})
    return HTMLResponse(content=content)


@router.get("/third_party_config", response_class=HTMLResponse)
async def third_party_config(request: Request):
    """第三方配置"""
    content = render_template("third_party_config.html", {"request": request})
    return HTMLResponse(content=content)