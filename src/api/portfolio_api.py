#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/portfolio_api.py

from fastapi import APIRouter, Query
from typing import Optional
from src.core.analysis.portfolio_manager import PortfolioManager
from src.core.storage.database import db_manager

router = APIRouter()
portfolio_manager = PortfolioManager()
db = db_manager


@router.get("/summary")
async def get_portfolio_summary():
    """获取投资组合概览"""
    return portfolio_manager.get_summary()


@router.get("/equity")
async def get_equity_curve(days: int = Query(30, ge=1, le=365)):
    """获取权益曲线"""
    df = portfolio_manager.get_equity_curve(days)
    if df.empty:
        return {'dates': [], 'values': []}
    return {
        'dates': df.index.strftime('%Y-%m-%d').tolist(),
        'values': df['equity'].tolist()
    }


@router.get("/positions")
async def get_positions():
    """获取当前持仓"""
    return portfolio_manager.get_positions()


@router.get("/trades")
async def get_trades(limit: int = Query(50, ge=1, le=1000),
                     symbol: Optional[str] = None,
                     start_date: Optional[str] = None,
                     end_date: Optional[str] = None):
    """获取交易记录"""
    return db.get_trades(symbol=symbol, start_date=start_date, end_date=end_date, limit=limit)


@router.post("/refresh")
async def refresh_portfolio():
    """手动刷新快照"""
    portfolio_manager.snapshot()
    return {'status': 'success', 'message': '快照已刷新'}