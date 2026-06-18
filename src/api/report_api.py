#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/report_api.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from src.core.analysis.report_generator import ReportGenerator
from src.core.storage.database import Database

router = APIRouter()
db = Database()


class ReportRequest(BaseModel):
    type: str
    start_date: str
    end_date: str
    strategy_id: Optional[str] = None


@router.post("/generate")
async def generate_report(request: ReportRequest):
    """生成策略报告"""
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
    return []