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
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text

router = APIRouter()


class OrderCreate(BaseModel):
    """创建订单请求"""
    account_id: int = Field(..., description="账户ID")
    symbol: str = Field(..., description="交易品种")
    side: str = Field(..., description="买卖方向: buy/sell")
    type: str = Field(default="limit", description="订单类型: limit/market")
    quantity: float = Field(..., description="数量")
    price: Optional[float] = Field(None, description="价格（市价单可不填）")


class OrderUpdate(BaseModel):
    """更新订单请求"""
    price: Optional[float] = None
    quantity: Optional[float] = None


@router.post("/orders", summary="创建订单")
async def create_order(order: OrderCreate):
    """创建新订单"""
    try:
        # 生成订单ID
        order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
        
        # 风控检查（TODO: 集成风控系统）
        
        # 插入数据库
        result = db_manager.execute(text("""
            INSERT INTO orders 
            (order_id, account_id, symbol, side, type, quantity, price, status, created_at, updated_at)
            VALUES 
            (:order_id, :account_id, :symbol, :side, :type, :quantity, :price, 'pending', :created_at, :updated_at)
            RETURNING id
        """), {
            "order_id": order_id,
            "account_id": order.account_id,
            "symbol": order.symbol,
            "side": order.side,
            "type": order.type,
            "quantity": order.quantity,
            "price": order.price,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })
        
        order_db_id = result.scalar()
        
        # TODO: 发送到交易网关
        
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
    account_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None)
):
    """获取订单列表"""
    try:
        offset = (page - 1) * page_size
        conditions = []
        params = {"limit": page_size, "offset": offset}
        
        if account_id:
            conditions.append("account_id = :account_id")
            params["account_id"] = account_id
        
        if status:
            conditions.append("status = :status")
            params["status"] = status
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        # 查询总数
        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM orders WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})
        
        total = count_result['total'] if count_result else 0
        
        # 查询列表
        rows = db_manager.fetch_all(text(f"""
            SELECT * FROM orders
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
async def get_order(order_id: int):
    """获取订单详情"""
    try:
        row = db_manager.fetch_one(text("""
            SELECT * FROM orders WHERE id = :id
        """), {"id": order_id})
        
        if not row:
            raise HTTPException(404, "订单不存在")
        
        return dict(row)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取订单详情失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/orders/{order_id}/cancel", summary="撤销订单")
async def cancel_order(order_id: int):
    """撤销订单"""
    try:
        # 检查订单状态
        order = db_manager.fetch_one(text("""
            SELECT status FROM orders WHERE id = :id
        """), {"id": order_id})
        
        if not order:
            raise HTTPException(404, "订单不存在")
        
        if order['status'] not in ['pending', 'partially_filled']:
            raise HTTPException(400, "订单状态不允许撤销")
        
        # 更新状态
        db_manager.execute(text("""
            UPDATE orders 
            SET status = 'cancelled', updated_at = :updated_at
            WHERE id = :id
        """), {"id": order_id, "updated_at": datetime.now()})
        
        # TODO: 发送到交易网关撤单
        
        return {"message": "订单已撤销"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"撤销订单失败: {e}")
        raise HTTPException(500, str(e))
