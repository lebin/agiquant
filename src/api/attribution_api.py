#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/attribution_api.py

from fastapi import APIRouter, Query
from typing import Optional
from src.core.analysis.performance_attribution import PerformanceAttribution
from src.core.storage.database import db_manager

router = APIRouter()


@router.get("/report")
async def get_attribution_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """获取完整归因报告"""
    db = db_manager
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    return analyzer.full_report()


@router.get("/by_symbol")
async def get_attribution_by_symbol(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """按品种归因"""
    db = db_manager
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    return analyzer.by_symbol().to_dict('records')


@router.get("/by_signal_type")
async def get_attribution_by_signal_type(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """按信号类型归因"""
    db = db_manager
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    return analyzer.by_signal_type().to_dict('records')


@router.get("/by_direction")
async def get_attribution_by_direction(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    """按多空方向归因"""
    db = db_manager
    analyzer = PerformanceAttribution(db)
    analyzer.load_data(start_date, end_date)
    return analyzer.by_direction().to_dict('records')