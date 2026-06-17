#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
参数优化 API
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Optional
from core.optimizer.strategy_optimizer import StrategyOptimizer
from core.backtest.vectorbt_runner import VectorBTRunner
from core.backtest.data_loader import BacktestDataLoader
from core.data.data_source_factory import DataSourceFactory

router = APIRouter()
runner = VectorBTRunner()
loader = BacktestDataLoader(DataSourceFactory())
optimizer = StrategyOptimizer(runner)

class OptimizeRequest(BaseModel):
    symbol: str
    param_ranges: Dict
    target_metric: str = "sharpe_ratio"
    n_trials: int = 50
    start_date: str
    end_date: str

@router.post("/run")
async def run_optimization(request: OptimizeRequest, background_tasks: BackgroundTasks):
    """执行参数优化"""
    df = loader.load_data(request.symbol, request.start_date, request.end_date)
    if df.empty:
        raise HTTPException(400, "数据为空，请检查日期范围")
        
    # 定义一个简单的策略函数（实际需从外部传入）
    def strategy_func(df, params):
        return {'buy': ..., 'sell': ...}
        
    result = optimizer.optimize(
        df=df,
        symbol=request.symbol,
        strategy_func=strategy_func,
        param_ranges=request.param_ranges,
        target_metric=request.target_metric,
        n_trials=request.n_trials
    )
    return result

@router.get("/history")
async def get_optimization_history(symbol: Optional[str] = None):
    """获取优化历史"""
    # 从数据库获取优化历史
    return {'history': []}