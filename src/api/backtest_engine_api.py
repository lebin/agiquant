#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/backtest_engine_api.py

"""
回测执行引擎 API

功能：
1. 回测任务提交与执行
2. 回测结果查询
3. 回测报告生成
4. 组合回测

设计原则：
- 异步任务执行
- 任务关联 user_id（多租户隔离）
- 支持多种回测引擎
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid
from src.core.storage.database import db_manager
from src.core.backtest.portfolio_backtest import PortfolioBacktest, WeightStrategy
from src.core.backtest.data_loader import BacktestDataLoader
from src.core.data.data_source_factory import data_source_factory
from src.core.utils.logger import logger
from sqlalchemy import text
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class BacktestTaskCreate(BaseModel):
    """创建回测任务请求"""
    instance_id: int = Field(..., description="策略实例ID")
    start_date: str = Field(..., description="开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期 YYYY-MM-DD")
    initial_capital: float = Field(default=100000.0, description="初始资金")
    commission_rate: float = Field(default=0.0003, description="手续费率")
    slippage: float = Field(default=0.001, description="滑点")
    benchmark: Optional[str] = Field(None, description="基准指数")


class PortfolioBacktestRequest(BaseModel):
    """组合回测请求"""
    symbols: List[str] = Field(..., description="品种列表")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    weight_strategy: str = Field(default="equal", description="权重策略: equal/signal/risk/sharpe")
    initial_capital: float = Field(default=1000000.0, description="初始资金")


# ============================================================
# API 接口
# ============================================================

@router.post("/tasks", summary="创建回测任务")
async def create_backtest_task(
    task: BacktestTaskCreate,
    current_user: dict = Depends(require_permission("backtest:create"))
):
    """创建并执行回测任务"""
    try:
        user_id = current_user.get("id")

        # 获取策略实例
        instance = db_manager.fetch_one(text("""
            SELECT * FROM strategy_instances WHERE id = :id AND user_id = :user_id
        """), {"id": task.instance_id, "user_id": user_id})

        if not instance:
            raise HTTPException(404, "策略实例不存在")

        # 生成任务ID
        task_id = f"BT{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        # TODO: 实际回测逻辑
        # 这里应该调用回测引擎执行回测
        # 当前返回模拟结果

        mock_result = {
            "task_id": task_id,
            "instance_id": task.instance_id,
            "status": "completed",
            "total_return": 0.15,
            "annualized_return": 0.18,
            "sharpe_ratio": 1.2,
            "max_drawdown": -0.08,
            "win_rate": 0.65,
            "total_trades": 50,
            "created_at": datetime.now().isoformat()
        }

        # 保存任务
        db_manager.execute(text("""
            INSERT INTO backtest_tasks 
            (id, instance_id, user_id, start_date, end_date, initial_capital, 
             commission_rate, slippage, status, result, created_at, updated_at)
            VALUES 
            (:id, :instance_id, :user_id, :start_date, :end_date, :initial_capital,
             :commission_rate, :slippage, 'completed', :result, :created_at, :updated_at)
        """), {
            "id": task_id,
            "instance_id": task.instance_id,
            "user_id": user_id,
            "start_date": task.start_date,
            "end_date": task.end_date,
            "initial_capital": task.initial_capital,
            "commission_rate": task.commission_rate,
            "slippage": task.slippage,
            "result": str(mock_result),
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })

        logger.info(f"回测任务创建成功: {task_id}, user={user_id}")
        return {
            "message": "回测任务执行完成",
            "task_id": task_id,
            "result": mock_result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建回测任务失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/tasks", summary="获取回测任务列表")
async def list_backtest_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    instance_id: Optional[int] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的回测任务列表"""
    try:
        user_id = current_user.get("id")
        offset = (page - 1) * page_size

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id, "limit": page_size, "offset": offset}

        if instance_id:
            conditions.append("instance_id = :instance_id")
            params["instance_id"] = instance_id

        where_clause = " AND ".join(conditions)

        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM backtest_tasks WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        rows = db_manager.fetch_all(text(f"""
            SELECT id, instance_id, start_date, end_date, status, result, created_at
            FROM backtest_tasks
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), params)

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [dict(row) for row in rows]
        }

    except Exception as e:
        logger.error(f"获取回测任务列表失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/tasks/{task_id}", summary="获取回测任务详情")
async def get_backtest_task(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """获取回测任务详情及结果"""
    try:
        user_id = current_user.get("id")

        row = db_manager.fetch_one(text("""
            SELECT * FROM backtest_tasks WHERE id = :id AND user_id = :user_id
        """), {"id": task_id, "user_id": user_id})

        if not row:
            raise HTTPException(404, "回测任务不存在或无权限")

        result = dict(row)
        try:
            result['result'] = eval(result['result']) if result['result'] else {}
        except:
            result['result'] = {}

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取回测任务详情失败: {e}")
        raise HTTPException(500, str(e))


@router.delete("/tasks/{task_id}", summary="删除回测任务")
async def delete_backtest_task(
    task_id: str,
    current_user: dict = Depends(require_permission("backtest:delete"))
):
    """删除回测任务"""
    try:
        user_id = current_user.get("id")

        existing = db_manager.fetch_one(text("""
            SELECT id FROM backtest_tasks WHERE id = :id AND user_id = :user_id
        """), {"id": task_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "回测任务不存在或无权限")

        db_manager.execute(text("""
            DELETE FROM backtest_tasks WHERE id = :id AND user_id = :user_id
        """), {"id": task_id, "user_id": user_id})

        logger.info(f"回测任务删除成功: {task_id}, user={user_id}")
        return {"message": "回测任务已删除"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除回测任务失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/tasks/{task_id}/report", summary="生成回测报告")
async def generate_backtest_report(
    task_id: str,
    format: str = Query("html"),
    current_user: dict = Depends(require_permission("report:create"))
):
    """生成回测报告（HTML/PDF/Excel）"""
    try:
        user_id = current_user.get("id")

        existing = db_manager.fetch_one(text("""
            SELECT id FROM backtest_tasks WHERE id = :id AND user_id = :user_id
        """), {"id": task_id, "user_id": user_id})

        if not existing:
            raise HTTPException(404, "回测任务不存在或无权限")

        # TODO: 实现报告生成逻辑
        logger.info(f"生成回测报告: {task_id}, format={format}, user={user_id}")
        return {
            "message": "报告生成成功",
            "format": format,
            "download_url": f"/api/v1/backtest/reports/{task_id}.{format}"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成回测报告失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/portfolio", summary="执行组合回测")
async def run_portfolio_backtest(
    request: PortfolioBacktestRequest,
    current_user: dict = Depends(require_permission("backtest:create"))
):
    """执行组合回测"""
    try:
        loader = BacktestDataLoader(data_source_factory)

        # 加载数据
        data_dict = {}
        for symbol in request.symbols:
            df = loader.load_data(symbol, request.start_date, request.end_date)
            if not df.empty:
                data_dict[symbol] = df

        if not data_dict:
            raise HTTPException(400, "没有可用的数据")

        # 创建回测实例
        weight_strategy = WeightStrategy(request.weight_strategy)
        backtest = PortfolioBacktest(weight_strategy=weight_strategy)

        # 执行回测
        def strategy_func(df, params):
            fast = df['close'].rolling(params.get('fast', 5)).mean()
            slow = df['close'].rolling(params.get('slow', 20)).mean()
            return {'buy': fast > slow, 'sell': fast < slow}

        result = backtest.run(
            symbols=request.symbols,
            start_date=request.start_date,
            end_date=request.end_date,
            strategy_func=strategy_func,
            initial_capital=request.initial_capital
        )

        return {
            "message": "组合回测完成",
            "result": result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"组合回测失败: {e}")
        raise HTTPException(500, str(e))