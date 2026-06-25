#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/backtest_api.py

"""
回测 API

功能：
1. 执行回测（VectorBT）
2. 执行回测对比
3. 获取回测任务列表
4. 获取回测结果

设计原则：
- 使用 BacktestDataLoader 和 VectorBTRunner
- 任务关联 user_id（多租户隔离）
- 支持异步回测任务
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Dict, List, Optional
from datetime import datetime
import uuid
from src.core.backtest.vectorbt_runner import VectorBTRunner
from src.core.backtest.backtest_compare import BacktestCompare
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

class BacktestRequest(BaseModel):
    """回测请求"""
    symbol: str
    start_date: str
    end_date: str
    params: Optional[Dict] = None
    strategy_id: Optional[str] = None


class CompareRequest(BaseModel):
    """回测对比请求"""
    symbol: str
    start_date: str
    end_date: str
    param_groups: List[Dict]


# ============================================================
# 初始化
# ============================================================

runner = VectorBTRunner()
compare = BacktestCompare()
loader = BacktestDataLoader(data_source_factory)


# ============================================================
# API 接口
# ============================================================

@router.post("/run", summary="执行回测")
async def run_backtest(
    request: BacktestRequest,
    current_user: dict = Depends(require_permission("backtest:create"))
):
    """
    执行回测（VectorBT）

    Args:
        request: 回测请求参数

    Returns:
        回测结果
    """
    try:
        user_id = current_user.get("id")
        task_id = f"BT{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        df = loader.load_data(request.symbol, request.start_date, request.end_date)
        if df.empty:
            raise HTTPException(400, "数据为空，请检查日期范围")

        # 示例策略函数（实际应从外部传入）
        def strategy_func(df, params):
            fast = df['close'].rolling(params.get('fast', 5)).mean()
            slow = df['close'].rolling(params.get('slow', 20)).mean()
            return {
                'buy': fast > slow,
                'sell': fast < slow
            }

        result = runner.run_backtest(df, request.symbol, strategy_func, request.params)

        # 保存回测任务
        db_manager.execute(text("""
            INSERT INTO backtest_tasks 
            (id, user_id, symbol, start_date, end_date, status, result, created_at, updated_at)
            VALUES 
            (:id, :user_id, :symbol, :start_date, :end_date, 'completed', :result, :created_at, :updated_at)
        """), {
            "id": task_id,
            "user_id": user_id,
            "symbol": request.symbol,
            "start_date": request.start_date,
            "end_date": request.end_date,
            "result": str(result),
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        })

        logger.info(f"回测完成: {task_id}, user={user_id}")
        return {
            "task_id": task_id,
            "result": result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"回测失败: {e}")
        raise HTTPException(500, str(e))


@router.post("/compare", summary="执行回测对比")
async def compare_backtest(
    request: CompareRequest,
    current_user: dict = Depends(require_permission("backtest:create"))
):
    """执行回测对比"""
    try:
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

        result = compare.compare(df, request.symbol, request.param_groups, strategy_func)
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"回测对比失败: {e}")
        raise HTTPException(500, str(e))


@router.get("/tasks", summary="获取回测任务列表")
async def list_backtest_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的回测任务列表（多租户隔离）"""
    try:
        user_id = current_user.get("id")
        offset = (page - 1) * page_size

        conditions = ["user_id = :user_id"]
        params = {"user_id": user_id, "limit": page_size, "offset": offset}

        if status:
            conditions.append("status = :status")
            params["status"] = status

        where_clause = " AND ".join(conditions)

        count_result = db_manager.fetch_one(text(f"""
            SELECT COUNT(*) as total FROM backtest_tasks WHERE {where_clause}
        """), {k: v for k, v in params.items() if k not in ["limit", "offset"]})

        total = count_result['total'] if count_result else 0

        rows = db_manager.fetch_all(text(f"""
            SELECT id, symbol, start_date, end_date, status, result, created_at, updated_at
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
        # 解析结果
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