#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/position_api.py

"""
持仓管理 API

功能：
1. 获取持仓列表
2. 同步持仓数据
3. 计算持仓盈亏
4. 持仓变化通知

设计原则：
- 支持多账户持仓管理
- 定时同步任务支持
- 盈亏计算准确
- 多租户隔离
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text
from src.core.storage.session import get_db_session
from src.api.dependencies import get_current_user
import asyncio

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class PositionSyncRequest(BaseModel):
    """持仓同步请求"""
    account_id: str = Field(..., description="账户ID")
    force: bool = Field(default=False, description="是否强制同步")


# ============================================================
# API 接口
# ============================================================

@router.get("/positions", summary="获取持仓列表")
async def list_positions(
    account_id: Optional[str] = Query(None, description="账户ID筛选"),
    symbol: Optional[str] = Query(None, description="品种筛选"),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的持仓列表（多租户隔离）"""
    try:
        user_id = current_user.get("user_id")

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id}

        if account_id:
            conditions.append("account_id = :account_id")
            params["account_id"] = account_id

        if symbol:
            conditions.append("symbol = :symbol")
            params["symbol"] = symbol

        where_clause = " AND ".join(conditions)

        rows = db_manager.fetch_all(text(f"""
            SELECT * FROM positions
            WHERE {where_clause}
            ORDER BY symbol
        """), params)

        positions = []
        for row in rows:
            pos = dict(row)
            # 计算盈亏
            if 'avg_price' in pos and 'current_price' in pos and 'qty' in pos:
                cost = pos['avg_price'] * pos['qty']
                market_value = pos['current_price'] * pos['qty']
                pos['pnl'] = market_value - cost
                pos['pnl_pct'] = (pos['pnl'] / cost) * 100 if cost > 0 else 0
            positions.append(pos)

        return {"items": positions}

    except Exception as e:
        logger.error(f"获取持仓列表失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/positions/{symbol}", summary="获取单个品种持仓")
async def get_position(
    symbol: str,
    current_user: dict = Depends(get_current_user)
):
    """获取单个品种的持仓详情"""
    try:
        user_id = current_user.get("user_id")

        row = db_manager.fetch_one(text("""
            SELECT * FROM positions WHERE symbol = :symbol AND user_id = :user_id
        """), {"symbol": symbol, "user_id": user_id})

        if not row:
            raise HTTPException(404, "持仓不存在")

        pos = dict(row)
        # 计算盈亏
        if 'avg_price' in pos and 'current_price' in pos and 'qty' in pos:
            cost = pos['avg_price'] * pos['qty']
            market_value = pos['current_price'] * pos['qty']
            pos['pnl'] = market_value - cost
            pos['pnl_pct'] = (pos['pnl'] / cost) * 100 if cost > 0 else 0

        return pos

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取持仓详情失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/positions/sync", summary="同步持仓")
async def sync_positions(
    request: PositionSyncRequest,
    current_user: dict = Depends(get_current_user)
):
    """同步指定账户的持仓数据"""
    try:
        user_id = current_user.get("user_id")
        logger.info(f"开始同步持仓: account_id={request.account_id}, user={user_id}")

        # 模拟从交易接口获取持仓数据
        positions = await _fetch_positions_from_broker(request.account_id)

        if not positions:
            return {"message": "未获取到持仓数据", "count": 0}

        # 更新或插入持仓记录（关联 user_id）
        count = 0
        for pos in positions:
            await _save_position(pos, request.account_id, user_id)
            count += 1

        logger.info(f"持仓同步完成: {count} 条记录, user={user_id}")
        return {"message": "持仓同步成功", "count": count}

    except Exception as e:
        logger.error(f"持仓同步失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/positions/sync/all", summary="同步所有账户持仓")
async def sync_all_positions(
    current_user: dict = Depends(get_current_user)
):
    """同步当前用户所有账户的持仓数据"""
    try:
        user_id = current_user.get("user_id")

        # 获取用户的所有账户
        accounts = db_manager.fetch_all(text("""
            SELECT id FROM funding_accounts WHERE user_id = :user_id AND status = 'active'
        """), {"user_id": user_id})

        total_count = 0
        for acc in accounts:
            account_id = acc['id']
            try:
                positions = await _fetch_positions_from_broker(account_id)
                for pos in positions:
                    await _save_position(pos, account_id, user_id)
                    total_count += 1
            except Exception as e:
                logger.error(f"同步账户 {account_id} 持仓失败: {e}")

        logger.info(f"所有账户持仓同步完成: {total_count} 条, user={user_id}")
        return {"message": "所有账户持仓同步完成", "total_count": total_count}

    except Exception as e:
        logger.error(f"同步所有账户持仓失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/positions/summary", summary="持仓汇总")
async def get_position_summary(
    account_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """获取持仓汇总信息"""
    try:
        user_id = current_user.get("user_id")

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id}

        if account_id:
            conditions.append("account_id = :account_id")
            params["account_id"] = account_id

        where_clause = " AND ".join(conditions)

        result = db_manager.fetch_one(text(f"""
            SELECT 
                SUM(qty) as total_qty,
                SUM(avg_price * qty) as total_cost,
                SUM(current_price * qty) as total_market_value,
                SUM(unrealized_pnl) as total_unrealized_pnl,
                COUNT(DISTINCT symbol) as symbol_count
            FROM positions
            WHERE {where_clause}
        """), params)

        if not result:
            return {
                "total_qty": 0,
                "total_cost": 0,
                "total_market_value": 0,
                "total_unrealized_pnl": 0,
                "symbol_count": 0,
                "pnl_pct": 0
            }

        summary = {
            "total_qty": result['total_qty'] or 0,
            "total_cost": result['total_cost'] or 0,
            "total_market_value": result['total_market_value'] or 0,
            "total_unrealized_pnl": result['total_unrealized_pnl'] or 0,
            "symbol_count": result['symbol_count'] or 0
        }

        if summary['total_cost'] > 0:
            summary['pnl_pct'] = (summary['total_unrealized_pnl'] / summary['total_cost']) * 100
        else:
            summary['pnl_pct'] = 0

        return summary

    except Exception as e:
        logger.error(f"获取持仓汇总失败: {e}")
        raise HTTPException(500, str(e))


# ============================================================
# 内部辅助函数
# ============================================================

async def _fetch_positions_from_broker(account_id: str) -> list:
    """模拟从交易接口获取持仓数据"""
    await asyncio.sleep(0.1)  # 模拟网络延迟

    # 模拟持仓数据
    return [
        {
            "symbol": "SHFE.rb2501",
            "qty": 10,
            "avg_price": 3450.0,
            "current_price": 3500.0,
            "unrealized_pnl": 500.0
        },
        {
            "symbol": "SHFE.cu2502",
            "qty": 5,
            "avg_price": 72000.0,
            "current_price": 72500.0,
            "unrealized_pnl": 2500.0
        },
        {
            "symbol": "000001.SZ",
            "qty": 1000,
            "avg_price": 10.5,
            "current_price": 11.2,
            "unrealized_pnl": 700.0
        }
    ]


async def _save_position(pos_data: Dict[str, Any], account_id: str, user_id: str):
    """保存或更新持仓记录（关联 user_id）"""
    existing = db_manager.fetch_one(text("""
        SELECT id FROM positions 
        WHERE symbol = :symbol AND account_id = :account_id AND user_id = :user_id
    """), {"symbol": pos_data['symbol'], "account_id": account_id, "user_id": user_id})

    if existing:
        db_manager.execute(text("""
            UPDATE positions 
            SET qty = :qty, avg_price = :avg_price, current_price = :current_price,
                unrealized_pnl = :unrealized_pnl, updated_at = :updated_at
            WHERE id = :id
        """), {
            "id": existing['id'],
            "qty": pos_data['qty'],
            "avg_price": pos_data['avg_price'],
            "current_price": pos_data['current_price'],
            "unrealized_pnl": pos_data['unrealized_pnl'],
            "updated_at": datetime.now()
        })
    else:
        db_manager.execute(text("""
            INSERT INTO positions 
            (account_id, user_id, symbol, qty, avg_price, current_price, unrealized_pnl, timestamp, created_at)
            VALUES 
            (:account_id, :user_id, :symbol, :qty, :avg_price, :current_price, :unrealized_pnl, :timestamp, :created_at)
        """), {
            "account_id": account_id,
            "user_id": user_id,
            "symbol": pos_data['symbol'],
            "qty": pos_data['qty'],
            "avg_price": pos_data['avg_price'],
            "current_price": pos_data['current_price'],
            "unrealized_pnl": pos_data['unrealized_pnl'],
            "timestamp": datetime.now(),
            "created_at": datetime.now()
        })