#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/attribution_api.py

"""
归因分析 API

功能：
1. 获取完整归因报告
2. 按品种归因
3. 按信号类型归因
4. 按多空方向归因

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 PerformanceAttribution 进行归因分析
"""

from fastapi import APIRouter, Query
from typing import Optional
from src.core.analysis.performance_attribution import PerformanceAttribution
from src.core.storage.database import db_manager
from src.core.utils.logger import logger

router = APIRouter()
db = db_manager


@router.get("/report")
async def get_attribution_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """获取完整归因报告"""
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    return analyzer.full_report()


@router.get("/by_symbol")
async def get_attribution_by_symbol(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """按品种归因"""
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    df = analyzer.by_symbol()
    return df.to_dict('records') if not df.empty else []


@router.get("/by_signal_type")
async def get_attribution_by_signal_type(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """按信号类型归因"""
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    df = analyzer.by_signal_type()
    return df.to_dict('records') if not df.empty else []


@router.get("/by_direction")
async def get_attribution_by_direction(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """按多空方向归因"""
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    df = analyzer.by_direction()
    return df.to_dict('records') if not df.empty else []