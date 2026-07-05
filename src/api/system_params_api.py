#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
系统参数 API

白皮书对应：第四章 可变动参数离线寻优 + 第六章 资金管理引擎
- 风控参数：N值比例、连续亏损降级、最大仓位比例
- 止损参数：江恩点数、保本触发、追踪止损
- 盈亏比参数：最低盈亏比、完美开仓盈亏比
- 提现规则：触发条件、提现比例
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


class RiskParams(BaseModel):
    """风控参数"""
    n_value_ratio: float = 0.10
    consecutive_loss_threshold: int = 2
    reduced_ratio: float = 0.05
    max_position_ratio: float = 0.25
    monthly_trade_limit: int = 10
    mecu_futures: int = 20000


class StopLossParams(BaseModel):
    """止损参数"""
    default_gann_points: int = 3
    breakeven_trigger: int = 5
    trailing_distance: int = 3


class ProfitRatioParams(BaseModel):
    """盈亏比参数"""
    min_ratio: float = 1.5
    perfect_ratio: float = 3.0


class WithdrawalParams(BaseModel):
    """提现规则"""
    trigger_profit_ratio: float = 0.20
    withdrawal_ratio: float = 0.50


# 全局参数存储（生产环境应存入数据库）
_params = {
    "risk": RiskParams().model_dump(),
    "stop_loss": StopLossParams().model_dump(),
    "profit_ratio": ProfitRatioParams().model_dump(),
    "withdrawal": WithdrawalParams().model_dump(),
}


@router.get("/params", summary="获取系统参数")
async def get_system_params(
    current_user: dict = Depends(get_current_user)
):
    """获取系统参数"""
    return {"code": 0, "data": _params}


@router.get("/params/risk", summary="获取风控参数")
async def get_risk_params(
    current_user: dict = Depends(get_current_user)
):
    """获取风控参数"""
    return {"code": 0, "data": _params["risk"]}


@router.put("/params/risk", summary="更新风控参数")
async def update_risk_params(
    params: RiskParams,
    current_user: dict = Depends(get_current_user)
):
    """更新风控参数"""
    _params["risk"] = params.model_dump()
    logger.info(f"风控参数已更新: user={current_user.get('user_id')}")
    return {"code": 0, "message": "风控参数更新成功"}


@router.get("/params/stop-loss", summary="获取止损参数")
async def get_stop_loss_params(
    current_user: dict = Depends(get_current_user)
):
    """获取止损参数"""
    return {"code": 0, "data": _params["stop_loss"]}


@router.put("/params/stop-loss", summary="更新止损参数")
async def update_stop_loss_params(
    params: StopLossParams,
    current_user: dict = Depends(get_current_user)
):
    """更新止损参数"""
    _params["stop_loss"] = params.model_dump()
    logger.info(f"止损参数已更新: user={current_user.get('user_id')}")
    return {"code": 0, "message": "止损参数更新成功"}


@router.get("/params/profit-ratio", summary="获取盈亏比参数")
async def get_profit_ratio_params(
    current_user: dict = Depends(get_current_user)
):
    """获取盈亏比参数"""
    return {"code": 0, "data": _params["profit_ratio"]}


@router.put("/params/profit-ratio", summary="更新盈亏比参数")
async def update_profit_ratio_params(
    params: ProfitRatioParams,
    current_user: dict = Depends(get_current_user)
):
    """更新盈亏比参数"""
    _params["profit_ratio"] = params.model_dump()
    logger.info(f"盈亏比参数已更新: user={current_user.get('user_id')}")
    return {"code": 0, "message": "盈亏比参数更新成功"}


@router.get("/params/withdrawal", summary="获取提现规则")
async def get_withdrawal_params(
    current_user: dict = Depends(get_current_user)
):
    """获取提现规则"""
    return {"code": 0, "data": _params["withdrawal"]}


@router.put("/params/withdrawal", summary="更新提现规则")
async def update_withdrawal_params(
    params: WithdrawalParams,
    current_user: dict = Depends(get_current_user)
):
    """更新提现规则"""
    _params["withdrawal"] = params.model_dump()
    logger.info(f"提现规则已更新: user={current_user.get('user_id')}")
    return {"code": 0, "message": "提现规则更新成功"}
