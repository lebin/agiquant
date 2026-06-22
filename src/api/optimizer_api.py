#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/optimizer_api.py

"""
参数优化 API

功能：
1. 执行参数优化
2. 获取优化历史

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 StrategyOptimizer 进行参数优化
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
from src.core.optimizer.strategy_optimizer import StrategyOptimizer
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.backtest.data_loader import BacktestDataLoader
from src.core.data.data_source_factory import DataSourceFactory
from src.core.utils.logger import logger

router = APIRouter()
runner = VectorBTRunner()
loader = BacktestDataLoader(DataSourceFactory())
optimizer = StrategyOptimizer(runner)


class OptimizeRequest(BaseModel):
    """优化请求"""
    symbol: str
    param_ranges: Dict
    target_metric: str = "sharpe_ratio"
    n_trials: int = 50
    start_date: str
    end_date: str


@router.post("/run")
async def run_optimization(request: OptimizeRequest):
    """
    执行参数优化

    Args:
        request: 优化请求参数

    Returns:
        优化结果
    """
    df = loader.load_data(request.symbol, request.start_date, request.end_date)
    if df.empty:
        raise HTTPException(400, "数据为空，请检查日期范围")

    def strategy_func(df, params):
        fast = params.get('fast', 5)
        slow = params.get('slow', 20)
        fast_ma = df['close'].rolling(fast).mean()
        slow_ma = df['close'].rolling(slow).mean()
        return {
            'buy': fast_ma > slow_ma,
            'sell': fast_ma < slow_ma
        }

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
    """
    获取优化历史

    Args:
        symbol: 品种代码（可选）

    Returns:
        优化历史列表
    """
    return {'history': []}