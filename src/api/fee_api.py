#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/fee_api.py

"""
费用计算 API

功能：
1. 计算交易费用
2. 计算期货保证金

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 FeeCalculator 进行费用计算
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.config.fee_calculator import FeeCalculator
from src.core.utils.logger import logger

router = APIRouter()
fee_calculator = FeeCalculator()


class FeeCalculateRequest(BaseModel):
    """费用计算请求"""
    symbol: str
    quantity: int
    price: float
    side: str


@router.post("/calculate")
async def calculate_fee(request: FeeCalculateRequest):
    """
    计算费用

    Args:
        request: 费用计算请求参数

    Returns:
        费用明细
    """
    try:
        result = fee_calculator.calculate_cost(
            request.symbol,
            request.quantity,
            request.price,
            request.side
        )
        return {'symbol': request.symbol, **result}
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/margin/calculate")
async def calculate_margin(symbol: str, quantity: int, price: float):
    """
    计算期货保证金

    Args:
        symbol: 品种代码
        quantity: 数量
        price: 价格

    Returns:
        保证金信息
    """
    try:
        result = fee_calculator.calculate_futures_cost(symbol, quantity, price)
        return {'symbol': symbol, **result}
    except Exception as e:
        raise HTTPException(400, str(e))