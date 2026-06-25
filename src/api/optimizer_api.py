#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/optimizer_api.py

"""
参数优化 API

功能：
1. 执行参数优化（Optuna）
2. 获取优化历史
3. 组合优化（最大夏普/最小波动）

设计原则：
- 使用 StrategyOptimizer 进行参数优化
- 使用 PortfolioOptimizer 进行组合优化
- 支持多目标优化
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Dict, Optional, List
from datetime import datetime
import uuid
from src.core.optimizer.strategy_optimizer import StrategyOptimizer
from src.core.optimizer.portfolio_optimizer import PortfolioOptimizer
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.backtest.data_loader import BacktestDataLoader
from src.core.data.data_source_factory import data_source_factory
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from sqlalchemy import text
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class OptimizeRequest(BaseModel):
    """参数优化请求"""
    symbol: str
    param_ranges: Dict
    target_metric: str = "sharpe_ratio"
    n_trials: int = 50
    start_date: str
    end_date: str


class PortfolioOptimizeRequest(BaseModel):
    """组合优化请求"""
    symbols: List[str]
    start_date: str
    end_date: str
    method: str = "max_sharpe"  # max_sharpe / min_volatility / max_return


# ============================================================
# 初始化
# ============================================================

runner = VectorBTRunner()
loader = BacktestDataLoader(data_source_factory)
optimizer = StrategyOptimizer(runner)


# ============================================================
# API 接口
# ============================================================

@router.post("/run", summary="执行参数优化")
async def run_optimization(
    request: OptimizeRequest,
    current_user: dict = Depends(require_permission("optimizer:create"))
):
    """
    执行参数优化

    Args:
        request: 优化请求参数

    Returns:
        优化结果
    """
    try:
        user_id = current_user.get("id")
        run_id = f"OPT{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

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

        # 保存优化记录
        db_manager.execute(text("""
            INSERT INTO optimization_runs 
            (run_id, symbol, target_metric, param_ranges, best_params, best_value, n_trials, created_at)
            VALUES 
            (:run_id, :symbol, :target_metric, :param_ranges, :best_params, :best_value, :n_trials, :created_at)
        """), {
            "run_id": run_id,
            "symbol": request.symbol,
            "target_metric": request.target_metric,
            "param_ranges": str(request.param_ranges),
            "best_params": str(result['best_params']),
            "best_value": result['best_value'],
            "n_trials": request.n_trials,
            "created_at": datetime.now()
        })

        logger.info(f"参数优化完成: {run_id}, user={user_id}")
        return {
            "run_id": run_id,
            "best_params": result['best_params'],
            "best_value": result['best_value'],
            "n_trials": request.n_trials,
            "history": result.get('history', [])
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"参数优化失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/history", summary="获取优化历史")
async def get_optimization_history(
    symbol: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """
    获取优化历史

    Args:
        symbol: 品种代码（可选）
        limit: 返回数量限制

    Returns:
        优化历史列表
    """
    try:
        user_id = current_user.get("id")

        conditions = []
        params = {"limit": limit}

        # TODO: 添加 user_id 过滤
        if symbol:
            conditions.append("symbol = :symbol")
            params["symbol"] = symbol

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        rows = db_manager.fetch_all(text(f"""
            SELECT run_id, symbol, target_metric, best_params, best_value, n_trials, created_at
            FROM optimization_runs
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit
        """), params)

        return {
            "items": [dict(row) for row in rows],
            "count": len(rows)
        }

    except Exception as e:
        logger.error(f"获取优化历史失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/portfolio", summary="组合优化")
async def optimize_portfolio(
    request: PortfolioOptimizeRequest,
    current_user: dict = Depends(require_permission("optimizer:create"))
):
    """
    组合优化

    Args:
        request: 组合优化请求

    Returns:
        最优权重
    """
    try:
        # 加载数据
        returns_dict = {}
        for symbol in request.symbols:
            df = loader.load_data(symbol, request.start_date, request.end_date)
            if not df.empty:
                returns_dict[symbol] = df['close'].pct_change().dropna()

        if not returns_dict:
            raise HTTPException(400, "没有可用的数据")

        # 构建收益率矩阵
        import pandas as pd
        returns_df = pd.DataFrame(returns_dict)

        # 执行优化
        p_optimizer = PortfolioOptimizer()
        weights = p_optimizer.optimize(returns_df, method=request.method)

        return {
            "method": request.method,
            "weights": weights,
            "symbols": list(weights.keys())
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"组合优化失败: {e}")
        raise HTTPException(500, str(e))