#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/order_api.py

"""
订单管理 API

功能：
1. 订单CRUD
2. 订单状态跟踪
3. 成交回报处理
4. 订单幂等性保障

设计原则：
- 所有订单关联 user_id（多租户隔离）
- 支持幂等键（防重复提交）
- 订单状态变更通过 WebSocket 推送
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid
import hashlib
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class OrderCreate(BaseModel):
    """创建订单请求"""
    account_id: str = Field(..., description="账户ID")
    symbol: str = Field(..., description="交易品种")
    side: str = Field(..., description="买卖方向: buy/sell")
    type: str = Field(default="limit", description="订单类型: limit/market")
    quantity: float = Field(..., description="数量")
    price: Optional[float] = Field(None, description="价格（市价单可不填）")
    idempotent_key: Optional[str] = Field(None, description="幂等键（防重复提交）")


class OrderUpdate(BaseModel):
    """更新订单请求"""
    price: Optional[float] = None
    quantity: Optional[float] = None


# ============================================================
# 辅助函数
# ============================================================

def generate_idempotent_key(account_id: str, symbol: str, side: str, quantity: float) -> str:
    """生成幂等键"""
    data = f"{account_id}:{symbol}:{side}:{quantity}:{int(datetime.now().timestamp() / 60)}"
    return hashlib.sha256(data.encode()).hexdigest()[:32]


def check_idempotent(key: str) -> Optional[dict]:
    """检查幂等键是否已存在"""
    if not key:
        return None
    row = db_manager.fetch_one(text("""
        SELECT id, order_id, status FROM orders WHERE idempotent_key = :key
    """), {"key": key})
    return dict(row) if row else None


# ============================================================
# API 接口
# ============================================================

@router.post("/orders", summary="创建订单")
async def create_order(
    order: OrderCreate,
    current_user: dict = Depends(require_permission("order:create"))
):
    """创建新订单（支持幂等性）"""
    try:
        user_id = current_user.get("id")

        # 1. 幂等性检查
        idempotent_key = order.idempotent_key or generate_idempotent_key(
            order.account_id, order.symbol, order.side, order.quantity
        )
        existing = check_idempotent(idempotent_key)
        if existing:
            logger.info(f"幂等请求: {idempotent_key}, 返回已有订单 {existing.get('order_id')}")
            return {
                "id": existing['id'],
                "order_id": existing['order_id'],
                "message": "订单已存在（幂等返回）"
            }

        # 2. 生成订单ID
        order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        # 3. 风控检查（TODO: 集成风控系统）
        # 这里可以调用 risk_api 进行风控检查

        # 4. 插入数据库
        result = db_manager.execute(text("""
            INSERT INTO orders 
            (order_id, account_id, account_type, symbol, side, order_type, 
             quantity, price, status, user_id, order_ref, idempotent_key, created_at, updated_at)
            VALUES 
            (:order_id, :account_id, :account_type, :symbol, :side, :order_type,
             :quantity, :price, 'pending', :user_id, :order_ref, :idempotent_key, :created_at, :updated_at)
        """), {
            "order_id": order_id,
            "account_id": order.account_id,
            "account_type": "sim",
            "symbol": order.symbol,
            "side": order.side,
            "order_type": order.type,
            "quantity": order.quantity,
            "price": order.price,
            "user_id": user_id,
            "order_ref": "",
            "idempotent_key": idempotent_key,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })

        order_db_id = result.lastrowid

        # TODO: 发送到交易网关（异步）
        # 这里应该调用执行器提交订单

        logger.info(f"订单创建成功: {order_id}, user={user_id}")
        return {
            "id": order_db_id,
            "order_id": order_id,
            "message": "订单创建成功"
        }

    except Exception as e:
        logger.error(f"创建订单失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/orders", summary="获取订单列表")
async def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    account_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的订单列表（多租户隔离）"""
    try:
        user_id = current_user.get("id")
        offset = (page - 1) * page_size

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id, "limit": page_size, "offset": offset}

        if account_id:
            conditions.append("account_id = :account_id")
            params["account_id"] = account_id

        if status:
            conditions.append("status = :status")
            params["status"] = status

        if symbol:
            conditions.append("symbol = :symbol")
            params["symbol"] = symbol

        where_clause = " AND ".join(conditions)

        # 查询总数
        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM orders WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        # 查询列表
        rows = db_manager.fetch_all(text(f"""
            SELECT id, order_id, account_id, symbol, side, order_type, quantity, price,
                   filled_quantity, filled_price, status, created_at, updated_at
            FROM orders
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [dict(row) for row in rows]
        }

    except Exception as e:
        logger.error(f"获取订单列表失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/orders/{order_id}", summary="获取订单详情")
async def get_order(
    order_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取订单详情（校验所有权）"""
    try:
        user_id = current_user.get("id")

        row = db_manager.fetch_one(text("""
            SELECT * FROM orders WHERE id = :id AND user_id = :user_id
        """), {"id": order_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "订单不存在或无权限")

        return dict(row)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取订单详情失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/orders/{order_id}/cancel", summary="撤销订单")
async def cancel_order(
    order_id: int,
    current_user: dict = Depends(require_permission("order:cancel"))
):
    """撤销订单（校验所有权）"""
    try:
        user_id = current_user.get("id")

        # 检查订单状态和所有权
        order = db_manager.fetch_one(text("""
            SELECT id, status FROM orders WHERE id = :id AND user_id = :user_id
        """), {"id": order_id, "user_id": user_id})

        if not order:
            raise HTTPException(404, "订单不存在或无权限")

        if order['status'] not in ['pending', 'partial']:
            raise HTTPException(400, "订单状态不允许撤销")

        # 更新状态
        db_manager.execute(text("""
            UPDATE orders 
            SET status = 'cancelled', updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {"id": order_id, "updated_at": datetime.now(), "user_id": user_id})

        # TODO: 发送到交易网关撤单

        logger.info(f"订单已撤销: {order_id}, user={user_id}")
        return {"message": "订单已撤销"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"撤销订单失败: {e}")
        raise HTTPException(500, str(e))