#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/notification_api.py

"""
消息通知 API

功能：
1. 获取未读消息数量
2. 获取通知列表
3. 标记消息为已读
4. 全部标记已读
5. 获取用户通知配置
6. 更新用户通知配置

设计原则：
- 多租户隔离（user_id）
- 支持7种通知渠道
- 支持8种通知事件
- 配置加密存储
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
import uuid
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text
from src.core.storage.session import get_db_session
from src.api.dependencies import get_current_user

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class NotificationConfigUpdate(BaseModel):
    """通知配置更新"""
    enable_inapp: Optional[bool] = None
    enable_wecom: Optional[bool] = None
    wecom_webhook: Optional[str] = None
    enable_dingtalk: Optional[bool] = None
    dingtalk_webhook: Optional[str] = None
    enable_email: Optional[bool] = None
    email_address: Optional[str] = None
    enable_sms: Optional[bool] = None
    phone_number: Optional[str] = None
    notify_trade_filled: Optional[bool] = None
    notify_trade_cancelled: Optional[bool] = None
    notify_risk_triggered: Optional[bool] = None
    notify_strategy_start: Optional[bool] = None
    notify_strategy_stop: Optional[bool] = None
    notify_system_alert: Optional[bool] = None
    notify_daily_report: Optional[bool] = None


# ============================================================
# API 接口
# ============================================================

@router.get("/unread-count", summary="获取未读消息数量")
async def get_unread_count(
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的未读消息数量（红点数据源）"""
    user_id = current_user.get("user_id")

    try:
        result = db_manager.fetch_one(text("""
            SELECT COUNT(*) as cnt FROM notifications
            WHERE user_id = :user_id AND is_read = FALSE
        """), {"user_id": user_id})

        return {"count": result["cnt"] if result else 0}

    except Exception as e:
        logger.error(f"获取未读消息数失败: {e}")
        return {"count": 0}


@router.get("/list", summary="获取通知列表")
async def get_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    type: Optional[str] = Query(None, description="通知类型: system/trade/risk/strategy/report"),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的通知列表（分页）"""
    user_id = current_user.get("user_id")
    offset = (page - 1) * page_size

    try:
        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id, "limit": page_size, "offset": offset}

        if type:
            conditions.append("type = :type")
            params["type"] = type

        where_clause = " AND ".join(conditions)

        # 查询总数
        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as cnt FROM notifications WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result["cnt"] if count_result else 0

        # 查询列表
        rows = db_manager.fetch_all(text(f"""
            SELECT id, type, channel, title, content, link, is_read, created_at
            FROM notifications
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size
        }

    except Exception as e:
        logger.error(f"获取通知列表失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/{notification_id}/read", summary="标记消息为已读")
async def mark_as_read(
    notification_id: str,
    current_user: dict = Depends(get_current_user)
):
    """标记单条消息为已读"""
    user_id = current_user.get("user_id")

    try:
        result = db_manager.execute(text("""
            UPDATE notifications
            SET is_read = TRUE, read_at = :read_at
            WHERE id = :id AND user_id = :user_id AND is_read = FALSE
        """), {
            "id": notification_id,
            "user_id": user_id,
            "read_at": datetime.now()
        })

        if result.rowcount == 0:
            return {"message": "消息不存在或已读"}

        return {"message": "已标记为已读"}

    except Exception as e:
        logger.error(f"标记已读失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/mark-all-read", summary="全部标记已读")
async def mark_all_read(
    current_user: dict = Depends(get_current_user)
):
    """将所有未读消息标记为已读"""
    user_id = current_user.get("user_id")

    try:
        db_manager.execute(text("""
            UPDATE notifications
            SET is_read = TRUE, read_at = :read_at
            WHERE user_id = :user_id AND is_read = FALSE
        """), {
            "user_id": user_id,
            "read_at": datetime.now()
        })

        return {"message": "全部已读"}

    except Exception as e:
        logger.error(f"全部标记已读失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/config", summary="获取通知配置")
async def get_config(
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的通知配置"""
    user_id = current_user.get("user_id")

    try:
        config = db_manager.fetch_one(text("""
            SELECT * FROM notification_configs WHERE user_id = :user_id
        """), {"user_id": user_id})

        if not config:
            # 返回默认配置
            return {
                "enable_inapp": True,
                "enable_wecom": False,
                "wecom_webhook": "",
                "enable_dingtalk": False,
                "dingtalk_webhook": "",
                "enable_email": False,
                "email_address": "",
                "enable_sms": False,
                "phone_number": "",
                "notify_trade_filled": True,
                "notify_trade_cancelled": True,
                "notify_risk_triggered": True,
                "notify_strategy_start": True,
                "notify_strategy_stop": True,
                "notify_system_alert": True,
                "notify_daily_report": False
            }

        return dict(config)

    except Exception as e:
        logger.error(f"获取通知配置失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/config", summary="更新通知配置")
async def update_config(
    data: NotificationConfigUpdate,
    current_user: dict = Depends(get_current_user)
):
    """更新当前用户的通知配置"""
    user_id = current_user.get("user_id")

    try:
        # 构建更新语句
        updates = []
        params = {"user_id": user_id, "updated_at": datetime.now()}

        field_mapping = {
            "enable_inapp": "enable_inapp",
            "enable_wecom": "enable_wecom",
            "wecom_webhook": "wecom_webhook",
            "enable_dingtalk": "enable_dingtalk",
            "dingtalk_webhook": "dingtalk_webhook",
            "enable_email": "enable_email",
            "email_address": "email_address",
            "enable_sms": "enable_sms",
            "phone_number": "phone_number",
            "notify_trade_filled": "notify_trade_filled",
            "notify_trade_cancelled": "notify_trade_cancelled",
            "notify_risk_triggered": "notify_risk_triggered",
            "notify_strategy_start": "notify_strategy_start",
            "notify_strategy_stop": "notify_strategy_stop",
            "notify_system_alert": "notify_system_alert",
            "notify_daily_report": "notify_daily_report"
        }

        for field, db_field in field_mapping.items():
            value = getattr(data, field, None)
            if value is not None:
                updates.append(f"{db_field} = :{db_field}")
                params[db_field] = value

        if not updates:
            return {"message": "没有需要更新的配置"}

        # 检查配置是否存在
        existing = db_manager.fetch_one(text("""
            SELECT id FROM notification_configs WHERE user_id = :user_id
        """), {"user_id": user_id})

        if existing:
            # 更新
            update_sql = f"""
                UPDATE notification_configs
                SET {', '.join(updates)}, updated_at = :updated_at
                WHERE user_id = :user_id
            """
            db_manager.execute(text(update_sql), params)
        else:
            # 插入
            fields = list(field_mapping.values())
            placeholders = [f":{f}" for f in fields]
            insert_sql = f"""
                INSERT INTO notification_configs
                (user_id, {', '.join(fields)}, updated_at)
                VALUES (:user_id, {', '.join(placeholders)}, :updated_at)
            """
            db_manager.execute(text(insert_sql), params)

        logger.info(f"通知配置已更新: user={user_id}")
        return {"message": "配置已更新"}

    except Exception as e:
        logger.error(f"更新通知配置失败: {e}")
        raise HTTPException(500, str(e))