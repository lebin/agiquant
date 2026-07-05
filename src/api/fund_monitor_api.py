#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
资金监控 API

白皮书对应：第二章 2.3 子计划与MECU
- 资金流向监控
- 子计划权益变化
"""

from fastapi import APIRouter, Depends
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/monitor/fund/summary", summary="资金监控汇总")
async def get_fund_summary(
    current_user: dict = Depends(get_current_user)
):
    """获取资金监控汇总"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        # 查询账户汇总
        accounts = db_manager.fetch_all(text("""
            SELECT id, name, balance, status
            FROM funding_accounts
            WHERE user_id = :user_id
        """), {"user_id": user_id})

        total_balance = sum(a.get('balance', 0) for a in (accounts or []))

        # 查询子计划汇总
        plans = db_manager.fetch_all(text("""
            SELECT id, name, current_equity, status
            FROM trade_plans
            WHERE user_id = :user_id
        """), {"user_id": user_id})

        plan_summary = []
        for p in (plans or []):
            plan_summary.append({
                "id": p.get('id'),
                "name": p.get('name'),
                "equity": p.get('current_equity', 0),
                "status": p.get('status'),
            })

        return {
            "code": 0,
            "data": {
                "total_balance": round(total_balance, 2),
                "account_count": len(accounts or []),
                "plan_count": len(plans or []),
                "plans": plan_summary,
            }
        }
    except Exception as e:
        logger.error(f"资金监控查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/monitor/fund/flow", summary="资金流向")
async def get_fund_flow(
    current_user: dict = Depends(get_current_user)
):
    """获取资金流向数据"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        # 查询近期交易流水
        rows = db_manager.fetch_all(text("""
            SELECT t.symbol, t.direction, t.pnl, t.created_at, t.plan_id
            FROM trades t
            WHERE t.user_id = :user_id
            ORDER BY t.created_at DESC
            LIMIT 50
        """), {"user_id": user_id})

        flow_data = []
        for r in (rows or []):
            flow_data.append({
                "date": str(r.get('created_at', ''))[:10],
                "symbol": r.get('symbol'),
                "direction": r.get('direction'),
                "pnl": r.get('pnl'),
                "plan_id": r.get('plan_id'),
            })

        return {"code": 0, "data": {"items": flow_data, "total": len(flow_data)}}
    except Exception as e:
        logger.error(f"资金流向查询失败: {e}")
        return {"code": -1, "message": str(e)}
