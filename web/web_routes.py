#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Web 控制台路由
"""

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates
from pathlib import Path

router = APIRouter()
templates = Jinja2Templates(directory="web/templates")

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
async def config(request: Request):
    """配置管理"""
    return templates.TemplateResponse("config.html", {"request": request})

@router.get("/fee")
async def fee(request: Request):
    """费用计算"""
    return templates.TemplateResponse("fee_calculator.html", {"request": request})