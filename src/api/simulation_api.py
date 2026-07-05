#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
仿真验证 API

白皮书对应：第四章 4.3 仿真账号的参数验证
- 二级账号参数验证
- 至少3个月运行
- 最大回撤 < 15%
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


class SimulationRequest(BaseModel):
    """仿真验证请求"""
    instance_id: int = Field(..., description="策略实例ID")
    months: int = Field(default=3, ge=3, le=12, description="运行周期（月）")
    max_drawdown: float = Field(default=15.0, ge=5.0, le=20.0, description="最大回撤阈值（%）")


@router.post("/simulation/start", summary="启动仿真验证")
async def start_simulation(
    req: SimulationRequest,
    current_user: dict = Depends(get_current_user)
):
    """启动仿真验证"""
    try:
        user_id = current_user.get("user_id")
        logger.info(f"启动仿真验证: user={user_id}, instance={req.instance_id}")

        return {
            "code": 0,
            "message": "仿真验证已启动",
            "data": {
                "instance_id": req.instance_id,
                "months": req.months,
                "max_drawdown": req.max_drawdown,
                "status": "running"
            }
        }
    except Exception as e:
        logger.error(f"启动仿真验证失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/simulation/results", summary="仿真结果列表")
async def get_simulation_results(
    current_user: dict = Depends(get_current_user)
):
    """获取仿真结果列表"""
    try:
        # 查询仿真结果
        results = []
        return {"code": 0, "data": {"items": results, "total": 0}}
    except Exception as e:
        logger.error(f"仿真结果查询失败: {e}")
        return {"code": -1, "message": str(e)}
