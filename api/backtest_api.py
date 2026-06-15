#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
回测 API
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional
from core.backtest.vectorbt_runner import VectorBTRunner
from core.backtest.backtest_compare import BacktestCompare
from core.backtest.data_loader import BacktestDataLoader
from core.data.data_source_factory import DataSourceFactory

router = APIRouter()
runner = VectorBTRunner()
compare = BacktestCompare()
loader = BacktestDataLoader(DataSourceFactory())

class BacktestRequest(BaseModel):
    symbol: str
    start_date: str
    end_date: str
    params: Optional[Dict] = None

class CompareRequest(BaseModel):
    symbol: str
    start_date: str
    end_date: str
    param_groups: List[Dict]

@router.post("/run")
async def run_backtest(request: BacktestRequest):
    """执行回测"""
    df = loader.load_data(request.symbol, request.start_date, request.end_date)
    if df.empty:
        raise HTTPException(400, "数据为空，请检查日期范围")
        
    # 定义一个简单的策略函数（实际需从外部传入）
    def strategy_func(df, params):
        return {'buy': ..., 'sell': ...}
        
    result = runner.run_backtest(df, request.symbol, strategy_func, request.params)
    return result

@router.post("/compare")
async def compare_backtest(request: CompareRequest):
    """执行回测对比"""
    df = loader.load_data(request.symbol, request.start_date, request.end_date)
    if df.empty:
        raise HTTPException(400, "数据为空，请检查日期范围")
        
    def strategy_func(df, params):
        return {'buy': ..., 'sell': ...}
        
    return compare.compare(df, request.symbol, request.param_groups, strategy_func)