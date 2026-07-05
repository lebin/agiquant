#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
止损监控 API

白皮书对应：第七章 7.2 止损平仓后的再次开仓规则
- 初始硬止损：买入价 - 3个江恩点
- 保本价移动止损：浮盈达到5个江恩点后触发
- 趋势追踪止损：每日收盘上移至最高价 - 5个江恩点
- 周/月级防守止损：持仓超1周时使用
"""

from fastapi import APIRouter, Depends
from typing import Optional, List
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/stop-loss/monitor", summary="止损监控列表")
async def get_stop_loss_monitor(
    stop_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取止损监控数据"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        # 查询持仓并计算止损状态
        rows = db_manager.fetch_all(text("""
            SELECT p.symbol, p.direction, p.quantity, p.entry_price,
                   p.current_price, p.stop_loss_price, p.created_at, p.plan_id
            FROM positions p
            WHERE p.user_id = :user_id AND p.status = 'open'
            ORDER BY p.created_at DESC
        """), {"user_id": user_id})

        monitor_data = []
        for r in rows:
            entry = r.get('entry_price', 0)
            current = r.get('current_price') or entry
            stop_loss = r.get('stop_loss_price') or 0

            # 计算盈亏
            if r.get('direction') == 'long':
                pnl_pct = ((current - entry) / entry * 100) if entry else 0
                stop_distance = entry - stop_loss if stop_loss and entry else 0
            else:
                pnl_pct = ((entry - current) / entry * 100) if entry else 0
                stop_distance = stop_loss - entry if stop_loss and entry else 0

            # 判断止损状态
            if pnl_pct > 0:
                status = "保本止损"
            elif pnl_pct > -3:
                status = "追踪中"
            else:
                status = "接近止损"

            monitor_data.append({
                "symbol": r.get('symbol'),
                "direction": r.get('direction'),
                "entry_price": entry,
                "current_price": current,
                "stop_loss": stop_loss,
                "stop_distance": round(stop_distance, 2),
                "pnl_pct": round(pnl_pct, 2),
                "status": status,
                "plan_id": r.get('plan_id'),
            })

        return {"code": 0, "data": {"items": monitor_data, "total": len(monitor_data)}}
    except Exception as e:
        logger.error(f"止损监控查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/stop-loss/history", summary="止损历史记录")
async def get_stop_loss_history(
    symbol: Optional[str] = None,
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """获取止损历史记录"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        query = """
            SELECT t.symbol, t.direction, t.entry_price, t.exit_price,
                   t.exit_reason, t.pnl, t.created_at, t.plan_id
            FROM trades t
            WHERE t.user_id = :user_id AND t.exit_reason LIKE '%止损%'
        """
        params = {"user_id": user_id}

        if symbol:
            query += " AND t.symbol = :symbol"
            params["symbol"] = symbol

        query += " ORDER BY t.created_at DESC LIMIT :limit"
        params["limit"] = limit

        rows = db_manager.fetch_all(text(query), params)

        history = []
        for r in rows:
            history.append({
                "symbol": r.get('symbol'),
                "direction": r.get('direction'),
                "entry_price": r.get('entry_price'),
                "exit_price": r.get('exit_price'),
                "exit_reason": r.get('exit_reason'),
                "pnl": r.get('pnl'),
                "created_at": str(r.get('created_at', '')),
                "plan_id": r.get('plan_id'),
            })

        return {"code": 0, "data": {"items": history, "total": len(history)}}
    except Exception as e:
        logger.error(f"止损历史查询失败: {e}")
        return {"code": -1, "message": str(e)}
