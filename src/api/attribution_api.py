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
5. Brinson 归因（资产配置/择股/交互效应）

设计原则：
- 使用 PerformanceAttribution 进行归因分析
- 支持多维度归因
- 返回结构化数据供前端可视化
"""

from fastapi import APIRouter, Query, Depends
from typing import Optional
import pandas as pd
from src.core.analysis.performance_attribution import PerformanceAttribution
from src.core.analysis.brinson_attribution import BrinsonAttribution
from src.core.utils.logger import logger
from src.core.storage.session import get_db_session

router = APIRouter()


# ============================================================
# API 接口
# ============================================================

@router.get("/report", summary="获取完整归因报告")
async def get_attribution_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    """获取完整归因报告"""
    analyzer = PerformanceAttribution()
    analyzer.load_data(start_date, end_date)
    return analyzer.full_report()


@router.get("/by_symbol", summary="按品种归因")
async def get_attribution_by_symbol(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    """按品种归因"""
    analyzer = PerformanceAttribution()
    analyzer.load_data(start_date, end_date)
    df = analyzer.by_symbol()
    return df.to_dict('records') if not df.empty else []


@router.get("/by_signal_type", summary="按信号类型归因")
async def get_attribution_by_signal_type(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    """按信号类型归因"""
    analyzer = PerformanceAttribution()
    analyzer.load_data(start_date, end_date)
    df = analyzer.by_signal_type()
    return df.to_dict('records') if not df.empty else []


@router.get("/by_direction", summary="按多空方向归因")
async def get_attribution_by_direction(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    """按多空方向归因"""
    analyzer = PerformanceAttribution()
    analyzer.load_data(start_date, end_date)
    df = analyzer.by_direction()
    return df.to_dict('records') if not df.empty else []


@router.get("/brinson", summary="Brinson归因分析")
async def get_brinson_attribution(
    portfolio_weights: str = Query(..., description="组合权重JSON"),
    benchmark_weights: str = Query(..., description="基准权重JSON"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    """
    Brinson归因分析

    将超额收益分解为：
    1. 资产配置效应（Allocation Effect）
    2. 择股效应（Selection Effect）
    3. 交互效应（Interaction Effect）

    Returns:
        {
            total_excess: 总超额收益,
            allocation_effect: 资产配置效应,
            selection_effect: 择股效应,
            interaction_effect: 交互效应,
            allocation_pct: 配置效应占比,
            selection_pct: 择股效应占比,
            interaction_pct: 交互效应占比
        }
    """
    import json

    try:
        p_weights = json.loads(portfolio_weights)
        b_weights = json.loads(benchmark_weights)

        # 从数据库获取实际收益率数据
        from src.core.storage.database import db_manager
        returns = {}
        
        all_assets = set(p_weights.keys()) | set(b_weights.keys())
        for asset in all_assets:
            # 从交易记录计算收益率
            trades = db_manager.fetch_all(text("""
                SELECT symbol, side, quantity, price, pnl, created_at
                FROM trades 
                WHERE symbol = :symbol
                ORDER BY created_at DESC
                LIMIT 100
            """), {"symbol": asset})
            
            if trades and len(trades) > 0:
                total_pnl = sum(float(t.get('pnl', 0) or 0) for t in trades)
                total_value = sum(float(t.get('quantity', 0) or 0) * float(t.get('price', 0) or 0) for t in trades)
                returns[asset] = total_pnl / total_value if total_value > 0 else 0.05
            else:
                # 无交易数据时使用默认值
                returns[asset] = 0.05

        # 对于基准中没有但组合中有的资产，补充收益率
        for asset in p_weights.keys():
            if asset not in returns:
                returns[asset] = 0.03

        brinson = BrinsonAttribution(b_weights, returns)
        result = brinson.analyze(p_weights, returns)

        return result

    except Exception as e:
        logger.error(f"Brinson归因失败: {e}")
        return {
            "error": str(e),
            "total_excess": 0,
            "allocation_effect": 0,
            "selection_effect": 0,
            "interaction_effect": 0
        }