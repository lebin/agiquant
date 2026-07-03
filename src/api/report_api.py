#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/report_api.py

"""
报告生成 API

功能：
1. 生成策略报告
2. 获取报告列表
3. 下载报告
4. 定时报告配置

设计原则：
- 使用 ReportGenerator 生成报告
- 支持多格式导出（PDF/HTML/Excel）
- 支持定时报告（每日/每周/每月）
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
import os
from src.core.analysis.report_generator import ReportGenerator
from src.core.analysis.risk_metrics import RiskMetricsCalculator
from src.core.analysis.brinson_attribution import BrinsonAttribution
from src.core.analysis.monthly_heatmap import MonthlyHeatmapGenerator
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session
from src.api.dependencies import get_optional_user
from sqlalchemy import text

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class ReportRequest(BaseModel):
    """报告生成请求"""
    report_type: str  # strategy_performance / portfolio / attribution / risk_analysis / trade_summary
    start_date: str
    end_date: str
    strategy_id: Optional[str] = None
    format: str = "html"  # pdf / html / excel


class ScheduleReportRequest(BaseModel):
    """定时报告请求"""
    report_type: str
    frequency: str  # daily / weekly / monthly
    time: str  # HH:MM
    format: str = "html"
    recipients: list[str] = []  # 接收人列表


# ============================================================
# 辅助函数
# ============================================================

def get_report_generator():
    """获取报告生成器实例（按需创建）"""
    return ReportGenerator()


# ============================================================
# API 接口
# ============================================================

@router.post("/generate", summary="生成报告")
async def generate_report(
    request: ReportRequest,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    生成策略报告

    Args:
        request: 报告生成请求参数

    Returns:
        报告内容
    """
    user_id = current_user.get("user_id", "default") if current_user else "default"

    try:
        generator = get_report_generator()
        report = generator.generate_professional_report(
            strategy_id=request.strategy_id,
            start_date=request.start_date,
            end_date=request.end_date,
            benchmark='CSI300'
        )

        # 保存报告记录
        report_id = f"RPT{datetime.now().strftime('%Y%m%d%H%M%S')}"

        logger.info(f"报告生成成功: {report_id}, user={user_id}")
        return {
            "report_id": report_id,
            "report_type": request.report_type,
            "format": request.format,
            "data": report,
            "message": "报告生成成功"
        }

    except Exception as e:
        logger.error(f"生成报告失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/list", summary="获取报告列表")
async def list_reports(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    report_type: Optional[str] = None,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    获取报告列表

    Args:
        page: 页码
        page_size: 每页数量
        report_type: 报告类型过滤
        current_user: 当前用户信息

    Returns:
        报告列表
    """
    user_id = current_user.get("user_id", "default") if current_user else "default"
    offset = (page - 1) * page_size

    conditions = ["user_id = :user_id"]
    params = {"user_id": user_id, "limit": page_size, "offset": offset}

    if report_type:
        conditions.append("report_type = :report_type")
        params["report_type"] = report_type

    where_clause = " AND ".join(conditions)

    try:
        # 查询报告列表
        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM audit_logs 
            WHERE {where_clause} AND operation LIKE 'report%'
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        rows = db_manager.fetch_all(text(f"""
            SELECT id, operation as report_type, resource_id as report_id, 
                   detail as description, status, created_at
            FROM audit_logs
            WHERE {where_clause} AND operation LIKE 'report%'
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)

        items = []
        for row in rows:
            items.append({
                "id": row['id'],
                "report_id": row['report_id'] or f"RPT-{row['id']}",
                "report_type": row['report_type'].replace('report_', '') if row['report_type'] else 'unknown',
                "description": row['description'] or '',
                "status": row['status'] or 'completed',
                "created_at": str(row['created_at']) if row['created_at'] else ''
            })

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": items
        }
    except Exception as e:
        logger.error(f"获取报告列表失败: {e}")
        return {
            "total": 0,
            "page": page,
            "page_size": page_size,
            "items": []
        }


@router.get("/download/{report_id}", summary="下载报告")
async def download_report(
    report_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    下载报告文件

    Args:
        report_id: 报告ID
        current_user: 当前用户信息

    Returns:
        报告文件
    """
    user_id = current_user.get("user_id", "default") if current_user else "default"

    # 从存储查找报告文件
    report_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'reports')
    report_file = os.path.join(report_dir, f"{report_id}.html")

    if os.path.exists(report_file):
        from fastapi.responses import FileResponse
        logger.info(f"报告下载: {report_id}, user={user_id}")
        return FileResponse(report_file, filename=f"{report_id}.html")

    # 尝试从数据库查找
    try:
        row = db_manager.fetch_one(text("""
            SELECT detail FROM audit_logs 
            WHERE resource_id = :report_id AND user_id = :user_id
        """), {"report_id": report_id, "user_id": user_id})

        if row and row['detail']:
            from fastapi.responses import HTMLResponse
            return HTMLResponse(content=row['detail'])
    except Exception:
        pass

    logger.warning(f"报告文件未找到: {report_id}, user={user_id}")
    return {
        "message": "报告文件不存在",
        "report_id": report_id
    }


@router.post("/schedule", summary="创建定时报告")
async def create_schedule_report(
    request: ScheduleReportRequest,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    创建定时报告任务

    Args:
        request: 定时报告配置
        current_user: 当前用户信息

    Returns:
        创建结果
    """
    user_id = current_user.get("user_id", "default") if current_user else "default"
    schedule_id = f"SCH{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:4].upper()}"

    try:
        # 保存定时任务到数据库
        db_manager.execute(text("""
            INSERT INTO notification_configs 
            (name, config_type, config_json, user_id, is_active, created_at, updated_at)
            VALUES 
            (:name, :config_type, :config_json, :user_id, 1, :created_at, :updated_at)
        """), {
            "name": f"定时报告-{request.report_type}",
            "config_type": "report_schedule",
            "config_json": str({
                "report_type": request.report_type,
                "frequency": request.frequency,
                "time": request.time,
                "format": request.format,
                "recipients": request.recipients
            }),
            "user_id": user_id,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })

        logger.info(f"定时报告创建成功: {schedule_id}, freq={request.frequency}, user={user_id}")
        return {
            "message": "定时报告创建成功",
            "schedule_id": schedule_id
        }
    except Exception as e:
        logger.error(f"创建定时报告失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/schedules", summary="获取定时报告列表")
async def list_schedules(
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    获取定时报告任务列表

    Args:
        current_user: 当前用户信息

    Returns:
        定时报告列表
    """
    user_id = current_user.get("user_id", "default") if current_user else "default"

    try:
        rows = db_manager.fetch_all(text("""
            SELECT id, name, config_json, is_active, created_at
            FROM notification_configs
            WHERE user_id = :user_id AND config_type = 'report_schedule'
            ORDER BY created_at DESC
        """), {"user_id": user_id})

        items = []
        for row in rows:
            try:
                config = eval(row['config_json']) if row['config_json'] else {}
            except:
                config = {}
            items.append({
                "schedule_id": row['id'],
                "name": row['name'],
                "report_type": config.get('report_type', ''),
                "frequency": config.get('frequency', ''),
                "time": config.get('time', ''),
                "format": config.get('format', 'html'),
                "recipients": config.get('recipients', []),
                "is_active": bool(row['is_active']),
                "created_at": str(row['created_at']) if row['created_at'] else ''
            })

        return {"items": items}
    except Exception as e:
        logger.error(f"获取定时报告列表失败: {e}")
        return {"items": []}


@router.delete("/schedules/{schedule_id}", summary="删除定时报告")
async def delete_schedule(
    schedule_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """
    删除定时报告任务

    Args:
        schedule_id: 定时任务ID
        current_user: 当前用户信息

    Returns:
        删除结果
    """
    user_id = current_user.get("user_id", "default") if current_user else "default"

    try:
        db_manager.execute(text("""
            DELETE FROM notification_configs 
            WHERE id = :id AND user_id = :user_id AND config_type = 'report_schedule'
        """), {"id": schedule_id, "user_id": user_id})

        logger.info(f"定时报告删除成功: {schedule_id}, user={user_id}")
        return {"message": "定时报告已删除"}
    except Exception as e:
        logger.error(f"删除定时报告失败: {e}")
        raise HTTPException(500, str(e))