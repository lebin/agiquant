#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/backtest_api.py

"""
回测 API

功能：
1. 执行回测（VectorBT）
2. 执行回测对比

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 BacktestDataLoader 和 VectorBTRunner
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.backtest.backtest_compare import BacktestCompare
from src.core.backtest.data_loader import BacktestDataLoader
from src.core.data.data_source_factory import DataSourceFactory
from src.core.utils.logger import logger

router = APIRouter()
runner = VectorBTRunner()
compare = BacktestCompare()
loader = BacktestDataLoader(DataSourceFactory())


class BacktestRequest(BaseModel):
    """回测请求"""
    symbol: str
    start_date: str
    end_date: str
    params: Optional[Dict] = None


class CompareRequest(BaseModel):
    """回测对比请求"""
    symbol: str
    start_date: str
    end_date: str
    param_groups: List[Dict]


@router.post("/run")
async def run_backtest(request: BacktestRequest):
    """
    执行回测（VectorBT）

    Args:
        request: 回测请求参数

    Returns:
        回测结果
    """
    df = loader.load_data(request.symbol, request.start_date, request.end_date)
    if df.empty:
        raise HTTPException(400, "数据为空，请检查日期范围")

    # 示例策略函数（实际应从外部传入）
    def strategy_func(df, params):
        # 简单示例：双均线策略
        fast = df['close'].rolling(params.get('fast', 5)).mean()
        slow = df['close'].rolling(params.get('slow', 20)).mean()
        return {
            'buy': fast > slow,
            'sell': fast < slow
        }

    result = runner.run_backtest(df, request.symbol, strategy_func, request.params)
    return result


@router.post("/compare")
async def compare_backtest(request: CompareRequest):
    """
    执行回测对比

    Args:
        request: 回测对比请求参数

    Returns:
        对比结果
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

    return compare.compare(df, request.symbol, request.param_groups, strategy_func)