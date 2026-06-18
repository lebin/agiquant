#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/fee_api.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.config.fee_calculator import FeeCalculator

router = APIRouter()
fee_calculator = FeeCalculator()


class FeeCalculateRequest(BaseModel):
    symbol: str
    quantity: int
    price: float
    side: str


@router.post("/calculate")
async def calculate_fee(request: FeeCalculateRequest):
    """计算费用"""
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
    """计算期货保证金"""
    try:
        result = fee_calculator.calculate_futures_cost(symbol, quantity, price)
        return {'symbol': symbol, **result}
    except Exception as e:
        raise HTTPException(400, str(e))