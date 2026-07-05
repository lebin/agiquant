#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/audit_api.py

"""
审计日志 API

功能：
1. 获取审计日志列表
2. 获取日志详情
3. 导出审计日志
4. 记录审计日志（内部使用）

设计原则：
- 所有关键操作自动记录
- 多租户隔离（user_id）
- 支持分页和筛选
- 支持导出CSV格式
"""

from fastapi import APIRouter, HTTPException, Query, Depends, Response
from typing import Optional, Dict
from datetime import datetime
import csv
import io
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text
from src.core.storage.session import get_db_session

router = APIRouter()


# ============================================================
# API 接口
# ============================================================

async def _get_audit_logs_impl(
    page: int = 1,
    page_size: int = 20,
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    resource: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    status: Optional[str] = None,
):
    """内部实现：获取审计日志列表"""
    offset = (page - 1) * page_size

    try:
        conditions = []
        params = {"limit": page_size, "offset": offset}

        if user_id:
            conditions.append("user_id = :user_id")
            params["user_id"] = user_id

        if action:
            conditions.append("action = :action")
            params["action"] = action

        if resource:
            conditions.append("resource = :resource")
            params["resource"] = resource

        if status:
            conditions.append("status = :status")
            params["status"] = status

        if start_date:
            conditions.append("created_at >= :start_date")
            params["start_date"] = start_date

        if end_date:
            conditions.append("created_at <= :end_date")
            params["end_date"] = end_date

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        # 查询总数
        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM audit_logs WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        # 查询列表
        rows = db_manager.fetch_all(text(f"""
            SELECT id, user_id, action, resource, resource_id, details,
                   ip_address, user_agent, status, error_message, created_at
            FROM audit_logs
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
        logger.error(f"获取审计日志失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/logs", summary="获取审计日志列表")
async def get_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: Optional[str] = Query(None, description="用户ID筛选"),
    action: Optional[str] = Query(None, description="操作类型筛选"),
    resource: Optional[str] = Query(None, description="资源类型筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    status: Optional[str] = Query(None, pattern='^(success|failure)$'),
):
    """获取审计日志列表"""
    return await _get_audit_logs_impl(
        page=page, page_size=page_size, user_id=user_id,
        action=action, resource=resource, start_date=start_date,
        end_date=end_date, status=status
    )


@router.get("/logs/{log_id}", summary="获取审计日志详情")
async def get_audit_log_detail(
    log_id: int,
):
    """获取审计日志详情"""
    try:
        row = db_manager.fetch_one(text("""
            SELECT * FROM audit_logs WHERE id = :id
        """), {"id": log_id})

        if not row:
            raise HTTPException(404, "日志不存在")

        return dict(row)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取审计日志详情失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/export", summary="导出审计日志")
async def export_audit_logs(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    format: str = Query("csv", pattern='^(csv|json)$'),
):
    """
    导出审计日志

    Args:
        start_date: 开始日期
        end_date: 结束日期
        format: 导出格式 (csv/json)

    Returns:
        导出文件
    """
    try:
        conditions = []
        params = {}

        if start_date:
            conditions.append("created_at >= :start_date")
            params["start_date"] = start_date

        if end_date:
            conditions.append("created_at <= :end_date")
            params["end_date"] = end_date

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        rows = db_manager.fetch_all(text(f"""
            SELECT id, user_id, action, resource, resource_id, details,
                   ip_address, user_agent, status, error_message, created_at
            FROM audit_logs
            WHERE {where_clause}
            ORDER BY created_at DESC
        """), params)

        if format == "csv":
            # 导出为CSV
            output = io.StringIO()
            if rows:
                writer = csv.DictWriter(output, fieldnames=rows[0].keys())
                writer.writeheader()
                for row in rows:
                    writer.writerow(row)

            return Response(
                content=output.getvalue(),
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename=audit_logs_{datetime.now().strftime('%Y%m%d')}.csv"
                }
            )

        else:
            # 导出为JSON
            import json
            content = json.dumps([dict(row) for row in rows], indent=2, ensure_ascii=False, default=str)

            return Response(
                content=content,
                media_type="application/json",
                headers={
                    "Content-Disposition": f"attachment; filename=audit_logs_{datetime.now().strftime('%Y%m%d')}.json"
                }
            )

    except Exception as e:
        logger.error(f"导出审计日志失败: {e}")
        raise HTTPException(500, str(e))


# ============================================================
# 内部函数（用于记录审计日志）
# ============================================================

def log_audit(
    user_id: str,
    action: str,
    resource: str,
    resource_id: Optional[str] = None,
    details: Optional[Dict] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    status: str = "success",
    error_message: Optional[str] = None
):
    """记录审计日志（内部使用）"""
    import json

    try:
        db_manager.execute(text("""
            INSERT INTO audit_logs
            (user_id, action, resource, resource_id, details, ip_address, user_agent, status, error_message, created_at)
            VALUES
            (:user_id, :action, :resource, :resource_id, :details, :ip_address, :user_agent, :status, :error_message, :created_at)
        """), {
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "resource_id": resource_id,
            "details": json.dumps(details) if details else None,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "status": status,
            "error_message": error_message,
            "created_at": datetime.now()
        })
    except Exception as e:
        logger.error(f"记录审计日志失败: {e}")