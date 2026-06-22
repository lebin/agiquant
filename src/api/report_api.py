#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/report_api.py

"""
报告生成 API

功能：
1. 生成策略报告
2. 获取报告列表

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 ReportGenerator 生成报告
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from src.core.analysis.report_generator import ReportGenerator
from src.core.storage.database import db_manager
from src.core.utils.logger import logger

router = APIRouter()
db = db_manager


class ReportRequest(BaseModel):
    """报告生成请求"""
    type: str
    start_date: str
    end_date: str
    strategy_id: Optional[str] = None


@router.post("/generate")
async def generate_report(request: ReportRequest):
    """
    生成策略报告

    Args:
        request: 报告生成请求参数

    Returns:
        报告内容
    """
    generator = ReportGenerator(db)
    report = generator.generate_report(
        request.start_date,
        request.end_date,
        request.strategy_id
    )
    return report


@router.get("/list")
async def list_reports():
    """获取报告列表"""
    # TODO: 实现报告列表查询
    return []