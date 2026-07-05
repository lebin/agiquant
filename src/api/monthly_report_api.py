#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
月度报告 API

白皮书对应：第八章 8.2 计划核心看板 + 第十章 10.2 强制提现
- 月度盈亏统计
- 交易次数统计
- 提现记录
"""

from fastapi import APIRouter, Depends, Query
from typing import Optional
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/monthly/summary", summary="月度报告汇总")
async def get_monthly_summary(
    month: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取月度报告汇总"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        if not month:
            from datetime import datetime
            month = datetime.now().strftime("%Y-%m")

        # 月度交易统计
        stats = db_manager.fetch_one(text("""
            SELECT COUNT(*) as total_trades,
                   SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as win_count,
                   SUM(pnl) as total_pnl
            FROM trades
            WHERE user_id = :user_id
            AND strftime('%Y-%m', created_at) = :month
        """), {"user_id": user_id, "month": month})

        # 月度提现记录
        withdrawals = db_manager.fetch_all(text("""
            SELECT amount, created_at
            FROM withdrawals
            WHERE user_id = :user_id
            AND strftime('%Y-%m', created_at) = :month
            ORDER BY created_at DESC
        """), {"user_id": user_id, "month": month})

        total_withdrawal = sum(w.get('amount', 0) for w in (withdrawals or []))

        if stats:
            total = stats.get('total_trades', 0) or 0
            win = stats.get('win_count', 0) or 0
            return {
                "code": 0,
                "data": {
                    "month": month,
                    "stats": {
                        "total_trades": total,
                        "win_count": win,
                        "loss_count": total - win,
                        "win_rate": round(win / total * 100, 1) if total > 0 else 0,
                        "total_pnl": round(stats.get('total_pnl', 0) or 0, 2),
                    },
                    "withdrawal": {
                        "total": round(total_withdrawal, 2),
                        "count": len(withdrawals or []),
                    }
                }
            }

        return {"code": 0, "data": {"month": month, "stats": {"total_trades": 0, "win_count": 0, "loss_count": 0, "win_rate": 0, "total_pnl": 0}, "withdrawal": {"total": 0, "count": 0}}}
    except Exception as e:
        logger.error(f"月度报告查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/monthly/trades", summary="月度交易记录")
async def get_monthly_trades(
    month: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    current_user: dict = Depends(get_current_user)
):
    """获取月度交易记录"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        if not month:
            from datetime import datetime
            month = datetime.now().strftime("%Y-%m")

        rows = db_manager.fetch_all(text("""
            SELECT t.symbol, t.direction, t.entry_price, t.exit_price,
                   t.pnl, t.created_at, t.plan_id
            FROM trades t
            WHERE t.user_id = :user_id
            AND strftime('%Y-%m', t.created_at) = :month
            ORDER BY t.created_at DESC
            LIMIT :limit
        """), {"user_id": user_id, "month": month, "limit": limit})

        trades = []
        for r in (rows or []):
            trades.append({
                "date": str(r.get('created_at', ''))[:10],
                "symbol": r.get('symbol'),
                "direction": r.get('direction'),
                "entry_price": r.get('entry_price'),
                "exit_price": r.get('exit_price'),
                "pnl": r.get('pnl'),
                "plan_id": r.get('plan_id'),
            })

        return {"code": 0, "data": {"items": trades, "total": len(trades)}}
    except Exception as e:
        logger.error(f"月度交易记录查询失败: {e}")
        return {"code": -1, "message": str(e)}
