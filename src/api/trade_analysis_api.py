#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
成交分析 API

白皮书对应：第八章 8.1 每日成交台账
- 逐笔成交记录
- 胜率统计
- 盈亏分析
"""

from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import datetime, timedelta
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/analysis/trades", summary="成交分析列表")
async def get_trade_analysis(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    symbol: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    current_user: dict = Depends(get_current_user)
):
    """获取成交分析数据"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        query = """
            SELECT t.symbol, t.direction, t.entry_price, t.exit_price,
                   t.quantity, t.pnl, t.commission, t.hold_days,
                   t.created_at, t.plan_id
            FROM trades t
            WHERE t.user_id = :user_id
        """
        params = {"user_id": user_id}

        if start_date:
            query += " AND t.created_at >= :start_date"
            params["start_date"] = start_date
        if end_date:
            query += " AND t.created_at <= :end_date"
            params["end_date"] = end_date
        if symbol:
            query += " AND t.symbol = :symbol"
            params["symbol"] = symbol

        query += " ORDER BY t.created_at DESC LIMIT :limit"
        params["limit"] = limit

        rows = db_manager.fetch_all(text(query), params)

        trades = []
        total_pnl = 0
        win_count = 0
        loss_count = 0
        for r in rows:
            pnl = r.get('pnl', 0) or 0
            total_pnl += pnl
            if pnl > 0:
                win_count += 1
            elif pnl < 0:
                loss_count += 1

            trades.append({
                "date": str(r.get('created_at', ''))[:10],
                "symbol": r.get('symbol'),
                "direction": r.get('direction'),
                "entry_price": r.get('entry_price'),
                "exit_price": r.get('exit_price'),
                "quantity": r.get('quantity'),
                "pnl": pnl,
                "commission": r.get('commission', 0),
                "hold_days": r.get('hold_days', 0),
                "plan_id": r.get('plan_id'),
            })

        total_trades = win_count + loss_count
        win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
        avg_win = (sum(t['pnl'] for t in trades if t['pnl'] > 0) / win_count) if win_count > 0 else 0
        avg_loss = (sum(t['pnl'] for t in trades if t['pnl'] < 0) / loss_count) if loss_count > 0 else 0

        return {
            "code": 0,
            "data": {
                "items": trades,
                "total": len(trades),
                "stats": {
                    "total_trades": total_trades,
                    "win_count": win_count,
                    "loss_count": loss_count,
                    "win_rate": round(win_rate, 1),
                    "total_pnl": round(total_pnl, 2),
                    "avg_win": round(avg_win, 2),
                    "avg_loss": round(avg_loss, 2),
                }
            }
        }
    except Exception as e:
        logger.error(f"成交分析查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/analysis/summary", summary="成交分析汇总")
async def get_trade_summary(
    current_user: dict = Depends(get_current_user)
):
    """获取成交分析汇总数据"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        # 统计数据
        stats = db_manager.fetch_one(text("""
            SELECT COUNT(*) as total_trades,
                   SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as win_count,
                   SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as loss_count,
                   SUM(pnl) as total_pnl,
                   AVG(CASE WHEN pnl > 0 THEN pnl END) as avg_win,
                   AVG(CASE WHEN pnl < 0 THEN pnl END) as avg_loss
            FROM trades
            WHERE user_id = :user_id
        """), {"user_id": user_id})

        if stats:
            total = stats.get('total_trades', 0) or 0
            win = stats.get('win_count', 0) or 0
            return {
                "code": 0,
                "data": {
                    "total_trades": total,
                    "win_count": win,
                    "loss_count": stats.get('loss_count', 0) or 0,
                    "win_rate": round(win / total * 100, 1) if total > 0 else 0,
                    "total_pnl": round(stats.get('total_pnl', 0) or 0, 2),
                    "avg_win": round(stats.get('avg_win', 0) or 0, 2),
                    "avg_loss": round(stats.get('avg_loss', 0) or 0, 2),
                }
            }

        return {"code": 0, "data": {"total_trades": 0, "win_count": 0, "loss_count": 0, "win_rate": 0, "total_pnl": 0, "avg_win": 0, "avg_loss": 0}}
    except Exception as e:
        logger.error(f"成交汇总查询失败: {e}")
        return {"code": -1, "message": str(e)}
