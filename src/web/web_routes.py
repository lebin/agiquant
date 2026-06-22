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
from fastapi.templating import Jinja2Templates
from pathlib import Path

router = APIRouter()
templates = Jinja2Templates(directory="src/web/templates")


@router.get("/")
async def dashboard(request: Request):
    """仪表盘"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


@router.get("/positions")
async def positions(request: Request):
    """持仓管理"""
    return templates.TemplateResponse("positions.html", {"request": request})


@router.get("/strategy")
async def strategy(request: Request):
    """策略管理"""
    return templates.TemplateResponse("strategy.html", {"request": request})


@router.get("/backtest")
async def backtest(request: Request):
    """回测"""
    return templates.TemplateResponse("backtest.html", {"request": request})


@router.get("/compare")
async def compare(request: Request):
    """回测对比"""
    return templates.TemplateResponse("compare.html", {"request": request})


@router.get("/optimize")
async def optimize(request: Request):
    """参数优化"""
    return templates.TemplateResponse("optimize.html", {"request": request})


@router.get("/attribution")
async def attribution(request: Request):
    """归因分析"""
    return templates.TemplateResponse("attribution.html", {"request": request})


@router.get("/config")
async def config_page(request: Request):
    """配置管理"""
    return templates.TemplateResponse("config.html", {"request": request})


@router.get("/fee")
async def fee(request: Request):
    """费用计算"""
    return templates.TemplateResponse("fee_calculator.html", {"request": request})


@router.get("/symbols")
async def symbols(request: Request):
    """代码规范"""
    return templates.TemplateResponse("symbols.html", {"request": request})


@router.get("/accounts")
async def accounts(request: Request):
    """账户管理"""
    return templates.TemplateResponse("accounts.html", {"request": request})


@router.get("/third_party_config")
async def third_party_config(request: Request):
    """第三方配置"""
    return templates.TemplateResponse("third_party_config.html", {"request": request})