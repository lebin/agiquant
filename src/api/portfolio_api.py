#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/portfolio_api.py

"""
投资组合 API

功能：
1. 获取投资组合概览
2. 获取权益曲线
3. 获取当前持仓
4. 获取交易记录
5. 刷新快照

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 PortfolioManager 进行业务逻辑处理
"""

from fastapi import APIRouter, Query
from typing import Optional
from src.core.analysis.portfolio_manager import PortfolioManager
from src.core.storage.database import db_manager
from src.core.utils.logger import logger

router = APIRouter()
portfolio_manager = PortfolioManager()
db = db_manager


@router.get("/summary")
async def get_portfolio_summary():
    """
    获取投资组合概览

    Returns:
        包含总权益、现金、持仓数量、总收益率等信息
    """
    return portfolio_manager.get_summary()


@router.get("/equity")
async def get_equity_curve(days: int = Query(30, ge=1, le=365)):
    """
    获取权益曲线

    Args:
        days: 查询天数（1-365）

    Returns:
        日期和权益值列表
    """
    df = portfolio_manager.get_equity_curve(days)
    if df.empty:
        return {'dates': [], 'values': []}

    return {
        'dates': df.index.strftime('%Y-%m-%d').tolist(),
        'values': df['total_equity'].tolist()
    }


@router.get("/positions")
async def get_positions():
    """
    获取当前持仓

    Returns:
        当前所有持仓
    """
    return portfolio_manager.get_positions()


@router.get("/trades")
async def get_trades(
    limit: int = Query(50, ge=1, le=1000),
    symbol: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """
    获取交易记录

    Args:
        limit: 返回记录数
        symbol: 品种代码（可选）
        start_date: 开始日期（可选）
        end_date: 结束日期（可选）

    Returns:
        交易记录列表
    """
    return db.get_trades(symbol=symbol, start_date=start_date, end_date=end_date, limit=limit)


@router.post("/refresh")
async def refresh_portfolio():
    """
    手动刷新快照

    Returns:
        操作结果
    """
    portfolio_manager.snapshot()
    return {'status': 'success', 'message': '快照已刷新'}