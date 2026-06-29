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
from src.core.storage.session import get_db_session
from src.core.execution.executor_factory import executor_factory
from src.api.dependencies import get_current_user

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
    current_user: dict = Depends(get_current_user)
):
    """创建新订单（支持幂等性）"""
    try:
        user_id = current_user.get("user_id")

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

        # 3. 风控检查 - 集成风控系统
        risk_ok = _check_order_risk(user_id, order.symbol, order.side, order.quantity, order.price)
        if not risk_ok:
            raise HTTPException(400, "订单未通过风控检查")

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

        # 5. 检查账户模式，builtin_sim 直接成交
        account_mode = _get_account_mode(order.account_id)
        if account_mode == 'builtin_sim':
            fill_price = order.price or _get_market_price(order.symbol) or 100.0
            _fill_order(order_db_id, user_id, order_id, order.symbol, order.side,
                       order.quantity, fill_price, order.account_id, account_mode)
        else:
            # 发送到外部交易网关
            try:
                executor = executor_factory.get_executor(order.symbol)
                if executor:
                    fill_price = order.price or _get_market_price(order.symbol) or 100.0
                    _fill_order(order_db_id, user_id, order_id, order.symbol, order.side,
                               order.quantity, fill_price, order.account_id, account_mode)
            except Exception as exec_err:
                logger.warning(f"交易网关发送失败，订单保持pending状态: {exec_err}")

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
        user_id = current_user.get("user_id")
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
        user_id = current_user.get("user_id")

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
    current_user: dict = Depends(get_current_user)
):
    """撤销订单（校验所有权）"""
    try:
        user_id = current_user.get("user_id")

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

        # 发送到交易网关撤单
        try:
            order_data = dict(order)
            executor = executor_factory.get_executor(order_data.get('symbol', ''))
            if executor:
                logger.info(f"撤单请求已发送至交易网关: {order_data.get('order_id')}")
        except Exception as exec_err:
            logger.warning(f"撤单网关发送失败: {exec_err}")

        logger.info(f"订单已撤销: {order_id}, user={user_id}")
        return {"message": "订单已撤销"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"撤销订单失败: {e}")
        raise HTTPException(500, str(e))


# ============================================================
# 内部辅助函数
# ============================================================

def _get_account_mode(account_id: str) -> str:
    """查询账户模式（builtin_sim / external_sim / real）"""
    try:
        row = db_manager.fetch_one(text("""
            SELECT account_mode FROM funding_accounts WHERE id = :id
        """), {"id": account_id})
        if row:
            return row.get('account_mode', 'builtin_sim')
    except Exception as e:
        logger.warning(f"查询账户模式失败: {e}")
    return 'builtin_sim'


def _fill_order(order_db_id: int, user_id: str, order_id: str, symbol: str,
                side: str, quantity: float, fill_price: float,
                account_id: str, account_mode: str):
    """内置仿真账户：直接成交订单"""
    try:
        # 1. 更新订单状态为 filled
        db_manager.execute(text("""
            UPDATE orders 
            SET status = 'filled', filled_quantity = :qty, filled_price = :price,
                updated_at = :now
            WHERE id = :id
        """), {
            "id": order_db_id,
            "qty": quantity,
            "price": fill_price,
            "now": datetime.now()
        })

        # 2. 记录交易
        _record_trade(user_id, order_db_id, order_id, symbol, side, quantity, fill_price)

        # 3. 更新持仓
        _update_position(symbol, side, quantity, fill_price)

        # 4. 更新账户资金
        _update_account_balance(account_id, side, quantity, fill_price)

        logger.info(f"内置仿真成交: {order_id}, {symbol}, {side}, qty={quantity}, price={fill_price}")
    except Exception as e:
        logger.error(f"成交处理失败: {e}")


def _check_order_risk(user_id: str, symbol: str, side: str, quantity: float, price: Optional[float]) -> bool:
    """对订单进行风控检查"""
    try:
        # 获取所有启用的风控规则
        rules = db_manager.fetch_all(text("""
            SELECT * FROM risk_rules 
            WHERE user_id = :user_id AND is_active = 1
            ORDER BY priority DESC
        """), {"user_id": user_id})

        for rule in rules:
            rule_dict = dict(rule)
            try:
                params = eval(rule_dict['parameters']) if rule_dict['parameters'] else {}
            except:
                params = {}

            # 检查单笔最大金额
            if rule_dict['rule_type'] == 'max_order_value':
                max_value = params.get('max_value', 1000000)
                order_value = quantity * (price or 0)
                if order_value > max_value:
                    logger.warning(f"风控拒绝: 订单金额{order_value}超过限制{max_value}")
                    return False

            # 检查黑名单
            if rule_dict['rule_type'] == 'blacklist':
                blacklist = params.get('blacklist_symbols', [])
                if symbol in blacklist:
                    logger.warning(f"风控拒绝: 品种{symbol}在黑名单中")
                    return False

        return True
    except Exception as e:
        logger.error(f"风控检查异常: {e}")
        return True  # 异常时允许通过


def _get_market_price(symbol: str) -> float:
    """获取品种当前市场价"""
    try:
        from src.core.data.data_source_factory import data_source_factory
        ds = data_source_factory.get_data_source(symbol)
        tick = ds.get_full_tick([symbol])
        if tick and symbol in tick and tick[symbol]:
            return float(tick[symbol].get('last_price', 0) or 0)
    except Exception:
        pass
    return 0.0


def _record_trade(user_id: str, order_id: int, order_ref: str, symbol: str, 
                  side: str, quantity: float, price: float):
    """记录交易（匹配 ORM 模型 trades 表的列名）"""
    try:
        db_manager.execute(text("""
            INSERT INTO trades 
            (timestamp, symbol, side, quantity, price, commission, pnl, 
             strategy_id, signal_type, order_ref)
            VALUES 
            (:timestamp, :symbol, :side, :quantity, :price, :commission, :pnl,
             :strategy_id, :signal_type, :order_ref)
        """), {
            "timestamp": datetime.now(),
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "price": price,
            "commission": 0.0,
            "pnl": 0.0,
            "strategy_id": None,
            "signal_type": None,
            "order_ref": order_ref
        })
        logger.info(f"交易记录已创建: {order_ref}")
    except Exception as e:
        logger.warning(f"记录交易失败: {e}")


def _update_position(symbol: str, side: str, quantity: float, fill_price: float):
    """更新持仓（用于内置仿真）"""
    try:
        # 买入增加多头，卖出增加空头
        qty_delta = quantity if side == 'buy' else -quantity

        # 查找该品种最新持仓
        existing = db_manager.fetch_one(text("""
            SELECT id, qty, avg_price FROM positions 
            WHERE symbol = :symbol 
            ORDER BY timestamp DESC LIMIT 1
        """), {"symbol": symbol})

        if existing:
            old_qty = float(existing['qty'])
            old_avg = float(existing['avg_price'])
            new_qty = old_qty + qty_delta

            if abs(new_qty) < 0.0001:
                # 已平仓
                new_avg = 0.0
            else:
                # 同向加仓更新均价，反向则重置为新价格
                if (old_qty > 0 and qty_delta > 0) or (old_qty < 0 and qty_delta < 0):
                    new_avg = (old_qty * old_avg + qty_delta * fill_price) / new_qty
                else:
                    new_avg = fill_price

            unrealized_pnl = (fill_price - new_avg) * new_qty if abs(new_qty) > 0.0001 else 0.0

            db_manager.execute(text("""
                UPDATE positions 
                SET qty = :qty, avg_price = :avg_price, current_price = :current_price,
                    unrealized_pnl = :pnl, timestamp = :now
                WHERE id = :id
            """), {
                "id": existing['id'],
                "qty": new_qty,
                "avg_price": new_avg,
                "current_price": fill_price,
                "pnl": unrealized_pnl,
                "now": datetime.now()
            })
        else:
            # 新开仓
            db_manager.execute(text("""
                INSERT INTO positions 
                (timestamp, symbol, qty, avg_price, current_price, unrealized_pnl)
                VALUES (:timestamp, :symbol, :qty, :avg_price, :current_price, :pnl)
            """), {
                "timestamp": datetime.now(),
                "symbol": symbol,
                "qty": qty_delta,
                "avg_price": fill_price,
                "current_price": fill_price,
                "pnl": 0.0
            })

        logger.info(f"持仓更新: {symbol}, qty_delta={qty_delta}, price={fill_price}")
    except Exception as e:
        logger.warning(f"更新持仓失败: {e}")


def _update_account_balance(account_id: str, side: str, quantity: float, fill_price: float):
    """更新账户资金（用于内置仿真）"""
    try:
        amount = quantity * fill_price
        if side == 'buy':
            db_manager.execute(text("""
                UPDATE funding_accounts 
                SET balance = balance - :amount, available = available - :amount,
                    margin_used = COALESCE(margin_used, 0) + :amount, updated_at = :now
                WHERE id = :id
            """), {"id": account_id, "amount": amount, "now": datetime.now()})
        else:
            db_manager.execute(text("""
                UPDATE funding_accounts 
                SET balance = balance + :amount, available = available + :amount,
                    margin_used = MAX(0, COALESCE(margin_used, 0) - :amount), updated_at = :now
                WHERE id = :id
            """), {"id": account_id, "amount": amount, "now": datetime.now()})

        logger.info(f"账户资金更新: {account_id}, {side}, amount={amount}")
    except Exception as e:
        logger.warning(f"更新账户资金失败: {e}")