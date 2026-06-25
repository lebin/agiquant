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
from typing import Optional
from datetime import datetime
from src.core.analysis.report_generator import ReportGenerator
from src.core.analysis.risk_metrics import RiskMetricsCalculator
from src.core.analysis.brinson_attribution import BrinsonAttribution
from src.core.analysis.monthly_heatmap import MonthlyHeatmapGenerator
from src.core.storage import db_manager
from src.core.utils.logger import logger
from src.api.dependencies import get_current_user, require_permission, require_permission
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
    current_user: dict = Depends(require_permission("report:create"))
):
    """
    生成策略报告

    Args:
        request: 报告生成请求参数

    Returns:
        报告内容
    """
    user_id = current_user.get("id")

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
    current_user: dict = Depends(get_current_user)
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
    user_id = current_user.get("id")

    # TODO: 从数据库查询报告列表
    return {
        "total": 0,
        "page": page,
        "page_size": page_size,
        "items": []
    }


@router.get("/download/{report_id}", summary="下载报告")
async def download_report(
    report_id: str,
    current_user: dict = Depends(require_permission("report:read"))
):
    """
    下载报告文件

    Args:
        report_id: 报告ID
        current_user: 当前用户信息

    Returns:
        报告文件
    """
    user_id = current_user.get("id")

    # TODO: 从存储获取报告文件
    logger.info(f"报告下载: {report_id}, user={user_id}")

    # 模拟返回
    return {
        "message": "报告下载功能开发中",
        "report_id": report_id
    }


@router.post("/schedule", summary="创建定时报告")
async def create_schedule_report(
    request: ScheduleReportRequest,
    current_user: dict = Depends(require_permission("report:create"))
):
    """
    创建定时报告任务

    Args:
        request: 定时报告配置
        current_user: 当前用户信息

    Returns:
        创建结果
    """
    user_id = current_user.get("id")

    # TODO: 保存定时任务到数据库
    logger.info(f"定时报告创建: {request.report_type}, freq={request.frequency}, user={user_id}")

    return {
        "message": "定时报告创建成功",
        "schedule_id": f"SCH{datetime.now().strftime('%Y%m%d%H%M%S')}"
    }


@router.get("/schedules", summary="获取定时报告列表")
async def list_schedules(
    current_user: dict = Depends(get_current_user)
):
    """
    获取定时报告任务列表

    Args:
        current_user: 当前用户信息

    Returns:
        定时报告列表
    """
    user_id = current_user.get("id")

    # TODO: 从数据库查询定时任务
    return {"items": []}


@router.delete("/schedules/{schedule_id}", summary="删除定时报告")
async def delete_schedule(
    schedule_id: str,
    current_user: dict = Depends(require_permission("report:delete"))
):
    """
    删除定时报告任务

    Args:
        schedule_id: 定时任务ID
        current_user: 当前用户信息

    Returns:
        删除结果
    """
    user_id = current_user.get("id")

    logger.info(f"定时报告删除: {schedule_id}, user={user_id}")
    return {"message": "定时报告已删除"}