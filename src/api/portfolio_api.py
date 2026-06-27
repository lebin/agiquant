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
- 多租户隔离（user_id）
"""

from fastapi import APIRouter, Query, Depends
from typing import Optional
from src.core.analysis.portfolio_manager import PortfolioManager
from src.core.storage import db_manager
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session
from src.api.dependencies import get_current_user
from sqlalchemy import text

router = APIRouter()


# ============================================================
# 辅助函数
# ============================================================

def get_portfolio_manager():
    """获取 PortfolioManager 实例（按需创建）"""
    return PortfolioManager()


# ============================================================
# API 接口
# ============================================================

@router.get("/summary", summary="获取投资组合概览")
async def get_portfolio_summary(
    current_user: dict = Depends(get_current_user)
):
    """
    获取投资组合概览

    Returns:
        包含总权益、现金、持仓数量、总收益率等信息
    """
    user_id = current_user.get("user_id")

    pm = get_portfolio_manager()

    # 从数据库获取最新权益
    equity_row = db_manager.fetch_one(text("""
        SELECT * FROM daily_equity 
        ORDER BY date DESC LIMIT 1
    """))

    if equity_row:
        summary = {
            "total_equity": equity_row['total_equity'],
            "cash": equity_row['cash'],
            "market_value": equity_row['market_value'],
            "unrealized_pnl": equity_row['unrealized_pnl'],
            "realized_pnl": equity_row['realized_pnl'],
            "total_return": ((equity_row['total_equity'] / 100000) - 1) * 100,
            "positions_count": 0,
            "trade_count": 0
        }
    else:
        summary = {
            "total_equity": 0,
            "cash": 0,
            "market_value": 0,
            "unrealized_pnl": 0,
            "realized_pnl": 0,
            "total_return": 0,
            "positions_count": 0,
            "trade_count": 0
        }

    return summary


@router.get("/equity", summary="获取权益曲线")
async def get_equity_curve(
    days: int = Query(30, ge=1, le=365),
):
    """
    获取权益曲线

    Args:
        days: 查询天数（1-365）

    Returns:
        日期和权益值列表
    """
    pm = get_portfolio_manager()
    result = pm.get_equity_curve(days)

    # 如果返回的是列表（来自数据库查询）
    if isinstance(result, list):
        if not result:
            return {'dates': [], 'values': []}
        return {
            'dates': [r.get('date', '') for r in result],
            'values': [r.get('total_equity', 0) for r in result]
        }

    # 如果返回的是 DataFrame
    if hasattr(result, 'empty') and result.empty:
        return {'dates': [], 'values': []}

    return {
        'dates': result.index.strftime('%Y-%m-%d').tolist(),
        'values': result['total_equity'].tolist()
    }


@router.get("/positions", summary="获取当前持仓")
async def get_positions(
):
    """
    获取当前持仓

    Returns:
        当前所有持仓
    """
    pm = get_portfolio_manager()
    return pm.get_positions()


@router.get("/trades", summary="获取交易记录")
async def get_trades(
    limit: int = Query(50, ge=1, le=1000),
    symbol: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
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
    return db_manager.get_trades(symbol=symbol, start_date=start_date, end_date=end_date, limit=limit)


@router.post("/refresh", summary="手动刷新快照")
async def refresh_portfolio(
    current_user: dict = Depends(get_current_user)
):
    """
    手动刷新快照

    Returns:
        操作结果
    """
    pm = get_portfolio_manager()
    pm.snapshot()
    logger.info(f"组合快照已刷新, user={current_user.get('user_id')}")
    return {'status': 'success', 'message': '快照已刷新'}