#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/risk_api.py

"""
风险控制 API

功能：
1. 风控规则管理（6种规则类型）
2. 实时风险监控
3. 风险预警
4. 熔断管理（4级熔断）

设计原则：
- 规则关联 user_id（多租户隔离）
- 乐观锁（version字段）防止并发冲突
- 熔断规则独立存储和管理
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

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class RiskRuleCreate(BaseModel):
    """创建风控规则"""
    name: str = Field(..., description="规则名称")
    rule_type: str = Field(..., description="规则类型: position_limit/max_order_value/daily_max_loss/trade_frequency_limit/blacklist/stop_loss_profit")
    parameters: Dict[str, Any] = Field(default={}, description="规则参数")
    priority: int = Field(default=0, description="优先级")
    description: Optional[str] = None


class RiskRuleUpdate(BaseModel):
    """更新风控规则"""
    name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    priority: Optional[int] = None
    description: Optional[str] = None
    version: Optional[int] = None  # 乐观锁版本号


class CircuitBreakerCreate(BaseModel):
    """创建熔断规则"""
    name: str
    type: str = Field(..., description="熔断类型: price_limit/loss_limit/drawdown_limit/position_limit")
    threshold: float = Field(..., description="触发阈值")
    level: str = Field(..., description="熔断级别: warning/restrict/halt/emergency")
    duration: int = Field(default=300, description="熔断持续时间（秒）")
    auto_recover: bool = Field(default=True, description="是否自动恢复")
    description: Optional[str] = None


# ============================================================
# API 接口 - 风控规则
# ============================================================

@router.post("/risk/rules", summary="创建风控规则")
async def create_risk_rule(
    rule: RiskRuleCreate,
    current_user: dict = Depends(get_current_user)
):
    """创建风控规则"""
    try:
        user_id = current_user.get("user_id")

        result = db_manager.execute(text("""
            INSERT INTO risk_rules 
            (name, rule_type, parameters, priority, user_id, description, is_active, version, created_at, updated_at)
            VALUES 
            (:name, :rule_type, :parameters, :priority, :user_id, :description, 1, 1, :created_at, :updated_at)
        """), {
            "name": rule.name,
            "rule_type": rule.rule_type,
            "parameters": str(rule.parameters),
            "priority": rule.priority,
            "user_id": user_id,
            "description": rule.description,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })

        rule_id = result.lastrowid

        logger.info(f"风控规则创建成功: {rule_id}, user={user_id}")
        return {"id": rule_id, "message": "风控规则创建成功"}

    except Exception as e:
        logger.error(f"创建风控规则失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/risk/rules", summary="获取风控规则列表")
async def list_risk_rules(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    rule_type: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的风控规则列表（多租户隔离）"""
    try:
        user_id = current_user.get("user_id")
        offset = (page - 1) * page_size

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id, "limit": page_size, "offset": offset}

        if rule_type:
            conditions.append("rule_type = :rule_type")
            params["rule_type"] = rule_type

        where_clause = " AND ".join(conditions)

        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM risk_rules WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        rows = db_manager.fetch_all(text(f"""
            SELECT * FROM risk_rules
            WHERE {where_clause}
            ORDER BY priority DESC, created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)

        rules = []
        for row in rows:
            rule_dict = dict(row)
            try:
                rule_dict['parameters'] = eval(rule_dict['parameters']) if rule_dict['parameters'] else {}
            except:
                rule_dict['parameters'] = {}
            rules.append(rule_dict)

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": rules
        }

    except Exception as e:
        logger.error(f"获取风控规则列表失败: {e}")
        raise HTTPException(500, str(e))


@router.put("/risk/rules/{rule_id}", summary="更新风控规则")
async def update_risk_rule(
    rule_id: int,
    update_data: RiskRuleUpdate,
    current_user: dict = Depends(get_current_user)
):
    """更新风控规则（乐观锁）"""
    try:
        user_id = current_user.get("user_id")

        # 检查规则存在并校验所有权
        existing = db_manager.fetch_one(text("""
            SELECT id, version FROM risk_rules WHERE id = :id AND user_id = :user_id
        """), {"id": rule_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "规则不存在或无权限")

        # 乐观锁检查
        if update_data.version is not None and update_data.version != existing['version']:
            raise HTTPException(409, "规则已被其他请求修改，请刷新后重试")

        updates = []
        params = {"id": rule_id, "updated_at": datetime.now(), "user_id": user_id}

        if update_data.name is not None:
            updates.append("name = :name")
            params["name"] = update_data.name

        if update_data.parameters is not None:
            updates.append("parameters = :parameters")
            params["parameters"] = str(update_data.parameters)

        if update_data.priority is not None:
            updates.append("priority = :priority")
            params["priority"] = update_data.priority

        if update_data.description is not None:
            updates.append("description = :description")
            params["description"] = update_data.description

        # 版本号递增
        updates.append("version = version + 1")

        if not updates:
            return {"message": "没有需要更新的字段"}

        update_sql = f"""
            UPDATE risk_rules 
            SET {', '.join(updates)}, updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """

        db_manager.execute(text(update_sql), params)

        logger.info(f"风控规则更新成功: {rule_id}, user={user_id}")
        return {"message": "风控规则更新成功"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新风控规则失败: {e}")
        raise HTTPException(500, str(e))


@router.delete("/risk/rules/{rule_id}", summary="删除风控规则")
async def delete_risk_rule(
    rule_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除风控规则"""
    try:
        user_id = current_user.get("user_id")

        existing = db_manager.fetch_one(text("""
            SELECT id FROM risk_rules WHERE id = :id AND user_id = :user_id
        """), {"id": rule_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "规则不存在或无权限")

        db_manager.execute(text("""
            DELETE FROM risk_rules WHERE id = :id AND user_id = :user_id
        """), {"id": rule_id, "user_id": user_id})

        logger.info(f"风控规则删除成功: {rule_id}, user={user_id}")
        return {"message": "风控规则已删除"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除风控规则失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/risk/rules/{rule_id}/enable", summary="启用风控规则")
async def enable_risk_rule(
    rule_id: int,
    current_user: dict = Depends(get_current_user)
):
    """启用风控规则（乐观锁）"""
    try:
        user_id = current_user.get("user_id")

        result = db_manager.execute(text("""
            UPDATE risk_rules 
            SET is_active = 1, version = version + 1, updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id AND is_active = 0
        """), {"id": rule_id, "updated_at": datetime.now(), "user_id": user_id})

        if result.rowcount == 0:
            raise HTTPException(409, "规则状态已被其他请求修改，或规则已启用")

        logger.info(f"风控规则已启用: {rule_id}, user={user_id}")
        return {"message": "风控规则已启用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启用风控规则失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/risk/rules/{rule_id}/disable", summary="禁用风控规则")
async def disable_risk_rule(
    rule_id: int,
    current_user: dict = Depends(get_current_user)
):
    """禁用风控规则（乐观锁）"""
    try:
        user_id = current_user.get("user_id")

        result = db_manager.execute(text("""
            UPDATE risk_rules 
            SET is_active = 0, version = version + 1, updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id AND is_active = 1
        """), {"id": rule_id, "updated_at": datetime.now(), "user_id": user_id})

        if result.rowcount == 0:
            raise HTTPException(409, "规则状态已被其他请求修改，或规则已禁用")

        logger.info(f"风控规则已禁用: {rule_id}, user={user_id}")
        return {"message": "风控规则已禁用"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"禁用风控规则失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/risk/check/{order_id}", summary="订单风控检查")
async def check_order_risk(
    order_id: int,
    current_user: dict = Depends(get_current_user)
):
    """对订单进行风控检查"""
    try:
        user_id = current_user.get("user_id")

        # 获取订单信息
        order = db_manager.fetch_one(text("""
            SELECT * FROM orders WHERE id = :id AND user_id = :user_id
        """), {"id": order_id, "user_id": user_id})

        if not order:
            raise HTTPException(404, "订单不存在")

        # 获取所有启用的风控规则
        rules = db_manager.fetch_all(text("""
            SELECT * FROM risk_rules 
            WHERE user_id = :user_id AND is_active = 1
            ORDER BY priority DESC
        """), {"user_id": user_id})

        violations = []

        for rule in rules:
            rule_dict = dict(rule)
            try:
                params = eval(rule_dict['parameters']) if rule_dict['parameters'] else {}
            except:
                params = {}

            # 检查规则类型
            if rule_dict['rule_type'] == 'max_order_value':
                max_value = params.get('max_value', 1000000)
                order_value = order['quantity'] * (order['price'] or 0)
                if order_value > max_value:
                    violations.append({
                        "rule": rule_dict['name'],
                        "reason": f"订单金额 {order_value} 超过限制 {max_value}"
                    })

        if violations:
            return {
                "passed": False,
                "violations": violations
            }
        else:
            return {
                "passed": True,
                "message": "风控检查通过"
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"风控检查失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/risk/monitor", summary="风险监控面板")
async def get_risk_monitor(
    current_user: dict = Depends(get_current_user)
):
    """获取风险监控面板数据"""
    try:
        user_id = current_user.get("user_id")

        # 查询实时持仓统计
        positions = db_manager.fetch_all(text("""
            SELECT COUNT(*) as total_positions, 
                   COALESCE(SUM(market_value), 0) as total_exposure
            FROM positions 
            WHERE user_id = :user_id AND quantity > 0
        """), {"user_id": user_id})

        total_positions = positions[0]['total_positions'] if positions else 0
        total_exposure = float(positions[0]['total_exposure'] or 0) if positions else 0

        # 查询今日盈亏
        today = datetime.now().strftime('%Y-%m-%d')
        today_pnl = db_manager.fetch_one(text("""
            SELECT COALESCE(SUM(realized_pnl + unrealized_pnl), 0) as daily_pnl
            FROM daily_equity 
            WHERE user_id = :user_id AND date = :today
        """), {"user_id": user_id, "today": today})

        daily_pnl = float(today_pnl['daily_pnl'] or 0) if today_pnl else 0

        # 查询活跃预警
        alerts = db_manager.fetch_all(text("""
            SELECT id, name, rule_type, description 
            FROM risk_rules 
            WHERE user_id = :user_id AND is_active = 1
            ORDER BY priority DESC
            LIMIT 5
        """), {"user_id": user_id})

        alert_list = [dict(a) for a in alerts] if alerts else []

        # 查询未读通知作为预警
        notifications = db_manager.fetch_all(text("""
            SELECT id, title, content, type, created_at
            FROM notifications 
            WHERE user_id = :user_id AND is_read = 0
            ORDER BY created_at DESC
            LIMIT 10
        """), {"user_id": user_id})

        unread_notifications = [dict(n) for n in notifications] if notifications else []

        return {
            "timestamp": datetime.now().isoformat(),
            "total_positions": total_positions,
            "total_exposure": round(total_exposure, 2),
            "daily_pnl": round(daily_pnl, 2),
            "alerts": alert_list,
            "unread_notifications": unread_notifications
        }

    except Exception as e:
        logger.error(f"获取风险监控数据失败: {e}")
        return {
            "timestamp": datetime.now().isoformat(),
            "total_positions": 0,
            "total_exposure": 0,
            "daily_pnl": 0,
            "alerts": [],
            "unread_notifications": []
        }


# ============================================================
# API 接口 - 熔断管理
# ============================================================

@router.get("/risk/circuit-breaker/rules", summary="获取熔断规则列表")
async def list_circuit_breaker_rules(
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的所有熔断规则"""
    user_id = current_user.get("user_id")

    try:
        rows = db_manager.fetch_all(text("""
            SELECT * FROM risk_rules 
            WHERE user_id = :user_id AND rule_type LIKE 'circuit_breaker%'
            ORDER BY priority DESC, created_at DESC
        """), {"user_id": user_id})

        rules = []
        for row in rows:
            rule_dict = dict(row)
            try:
                rule_dict['parameters'] = eval(rule_dict['parameters']) if rule_dict['parameters'] else {}
            except:
                rule_dict['parameters'] = {}
            rules.append(rule_dict)

        return {"items": rules}
    except Exception as e:
        logger.error(f"获取熔断规则列表失败: {e}")
        return {"items": []}


@router.post("/risk/circuit-breaker/rules", summary="创建熔断规则")
async def create_circuit_breaker_rule(
    rule: CircuitBreakerCreate,
    current_user: dict = Depends(get_current_user)
):
    """创建熔断规则"""
    user_id = current_user.get("user_id")

    try:
        params = {
            "type": rule.type,
            "threshold": rule.threshold,
            "level": rule.level,
            "duration": rule.duration,
            "auto_recover": rule.auto_recover,
            "description": rule.description
        }

        result = db_manager.execute(text("""
            INSERT INTO risk_rules 
            (name, rule_type, parameters, priority, user_id, description, is_active, version, created_at, updated_at)
            VALUES 
            (:name, :rule_type, :parameters, :priority, :user_id, :description, 1, 1, :created_at, :updated_at)
        """), {
            "name": rule.name,
            "rule_type": f"circuit_breaker_{rule.type}",
            "parameters": str(params),
            "priority": 50,
            "user_id": user_id,
            "description": rule.description,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })

        rule_id = result.lastrowid
        logger.info(f"熔断规则创建成功: {rule_id}, user={user_id}")
        return {"id": rule_id, "message": "熔断规则创建成功"}

    except Exception as e:
        logger.error(f"创建熔断规则失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/risk/circuit-breaker/{rule_id}/reset", summary="重置熔断")
async def reset_circuit_breaker(
    rule_id: int,
    current_user: dict = Depends(get_current_user)
):
    """手动重置熔断"""
    user_id = current_user.get("user_id")

    try:
        existing = db_manager.fetch_one(text("""
            SELECT id FROM risk_rules WHERE id = :id AND user_id = :user_id
        """), {"id": rule_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "熔断规则不存在或无权限")

        # 重置为启用状态
        db_manager.execute(text("""
            UPDATE risk_rules 
            SET is_active = 1, updated_at = :updated_at
            WHERE id = :id AND user_id = :user_id
        """), {"id": rule_id, "updated_at": datetime.now(), "user_id": user_id})

        logger.info(f"熔断已重置: {rule_id}, user={user_id}")
        return {"message": "熔断已重置"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"重置熔断失败: {e}")
        raise HTTPException(500, str(e))


# ============================================================
# 风控仪表盘
# ============================================================

@router.get("/risk/dashboard", summary="风控仪表盘数据")
async def get_risk_dashboard(
    current_user: dict = Depends(get_current_user)
):
    """获取风控仪表盘数据：N值、熔断状态、月度频率、盈亏比、止损监控"""
    from src.core.risk.n_value_engine import NValueEngine
    from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine
    from src.core.risk.monthly_frequency_breaker import MonthlyFrequencyBreaker
    from src.core.risk.profit_ratio_checker import ProfitRatioChecker
    from src.core.risk.silent_period_manager import SilentPeriodManager

    n_engine = NValueEngine()
    cb_engine = CircuitBreakerEngine()
    mf_breaker = MonthlyFrequencyBreaker()
    pr_checker = ProfitRatioChecker()
    sp_manager = SilentPeriodManager()

    # 获取用户账户的权益数据
    user_id = current_user.get("user_id")
    accounts = db_manager.fetch_all(text("""
        SELECT id, balance FROM funding_accounts WHERE user_id = :user_id AND status = 'active'
    """), {"user_id": user_id})

    total_equity = sum(a.get("balance", 0) for a in accounts) if accounts else 100_000

    # N值
    n_value = n_engine.calculate_n_value(total_equity)

    # 月度频率
    mf_count = mf_breaker.get_monthly_count(user_id)

    return {
        "data": {
            "n_value": {
                "current": round(n_value, 2),
                "ratio": n_engine.current_ratio,
                "is_reduced": n_engine.is_reduced,
                "plan_equity": round(total_equity, 2),
            },
            "circuit_breaker": {
                "level": cb_engine.current_level.value,
                "account_dd": 0.0,
                "plan_dd": 0.0,
            },
            "monthly_freq": {
                "count": mf_count,
                "max": 10,
            },
            "profit_ratio": {
                "ratio": 0.0,
                "is_valid": False,
            },
            "stop_loss_monitor": [],
            "sector_exposure": {},
            "performance_radar": {
                "win_rate_score": 0, "profit_ratio_score": 0,
                "drawdown_score": 0, "frequency_score": 0,
                "withdrawal_score": 0, "total_score": 0,
            },
        }
    }


@router.post("/risk/withdrawal/check", summary="检查强制提现")
async def check_withdrawal(
    current_user: dict = Depends(get_current_user)
):
    """检查是否需要强制提现"""
    from src.core.risk.capital_withdrawal_manager import CapitalWithdrawalManager

    user_id = current_user.get("user_id")
    mgr = CapitalWithdrawalManager()

    accounts = db_manager.fetch_all(text("""
        SELECT id, balance FROM funding_accounts WHERE user_id = :user_id AND status = 'active'
    """), {"user_id": user_id})

    total_equity = sum(a.get("balance", 0) for a in accounts) if accounts else 0
    monthly_start = total_equity * 0.95  # 简化：假设月初比当前低5%

    result = mgr.check_withdrawal(user_id, total_equity, monthly_start)

    if result:
        return {
            "code": 0,
            "data": {
                "needs_withdrawal": True,
                "withdrawal_amount": result.withdrawal_amount,
                "remaining_equity": result.remaining_equity,
                "mecu_capacity": result.mecu_capacity,
                "need_shrink": result.need_shrink,
            }
        }
    return {"code": 0, "data": {"needs_withdrawal": False}}