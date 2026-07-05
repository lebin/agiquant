#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
策略组合 API

白皮书对应：第七章 7.4 同板块共振
- 多策略组合运行
- 组合权重配置
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


class StrategyComboCreate(BaseModel):
    """创建策略组合"""
    name: str = Field(..., description="组合名称")
    strategy_ids: List[str] = Field(..., description="策略ID列表")
    weights: Optional[List[float]] = Field(None, description="策略权重")
    description: Optional[str] = None


@router.get("/combo/list", summary="策略组合列表")
async def list_strategy_combos(
    current_user: dict = Depends(get_current_user)
):
    """获取策略组合列表"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        rows = db_manager.fetch_all(text("""
            SELECT id, name, strategy_ids, weights, status, created_at
            FROM strategy_combos
            WHERE user_id = :user_id
            ORDER BY created_at DESC
        """), {"user_id": user_id})

        combos = []
        for r in (rows or []):
            import json
            combos.append({
                "id": r.get('id'),
                "name": r.get('name'),
                "strategy_ids": json.loads(r.get('strategy_ids', '[]')),
                "weights": json.loads(r.get('weights', '[]')),
                "status": r.get('status'),
                "created_at": str(r.get('created_at', '')),
            })

        return {"code": 0, "data": {"items": combos, "total": len(combos)}}
    except Exception as e:
        logger.error(f"策略组合查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.post("/combo/create", summary="创建策略组合")
async def create_strategy_combo(
    req: StrategyComboCreate,
    current_user: dict = Depends(get_current_user)
):
    """创建策略组合"""
    try:
        import json
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        db_manager.execute(text("""
            INSERT INTO strategy_combos (user_id, name, strategy_ids, weights, status, created_at)
            VALUES (:user_id, :name, :strategy_ids, :weights, 'active', datetime('now'))
        """), {
            "user_id": user_id,
            "name": req.name,
            "strategy_ids": json.dumps(req.strategy_ids),
            "weights": json.dumps(req.weights or []),
        })

        logger.info(f"策略组合创建成功: user={user_id}, name={req.name}")
        return {"code": 0, "message": "策略组合创建成功"}
    except Exception as e:
        logger.error(f"策略组合创建失败: {e}")
        return {"code": -1, "message": str(e)}


@router.delete("/combo/{combo_id}", summary="删除策略组合")
async def delete_strategy_combo(
    combo_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除策略组合"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = current_user.get("user_id")

        db_manager.execute(text("""
            DELETE FROM strategy_combos
            WHERE id = :combo_id AND user_id = :user_id
        """), {"combo_id": combo_id, "user_id": user_id})

        return {"code": 0, "message": "策略组合已删除"}
    except Exception as e:
        logger.error(f"策略组合删除失败: {e}")
        return {"code": -1, "message": str(e)}
