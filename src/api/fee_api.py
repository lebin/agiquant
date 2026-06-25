#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/fee_api.py

"""
费用计算 API

功能：
1. 计算交易费用（股票/期货）
2. 计算期货保证金
3. 获取费用配置

设计原则：
- 使用 FeeCalculator 进行费用计算
- 支持股票和期货两种费用模型
- 不依赖任何第三方数据源 SDK
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from src.config.fee_calculator import FeeCalculator
from src.core.utils.logger import logger
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()

# 创建费用计算器实例
fee_calculator = FeeCalculator()


# ============================================================
# 数据模型
# ============================================================

class FeeCalculateRequest(BaseModel):
    """费用计算请求"""
    symbol: str
    quantity: float
    price: float
    side: str  # buy / sell


class MarginCalculateRequest(BaseModel):
    """保证金计算请求"""
    symbol: str
    quantity: float
    price: float


# ============================================================
# API 接口
# ============================================================

@router.post("/calculate", summary="计算交易费用")
async def calculate_fee(
    request: FeeCalculateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    计算交易费用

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
        return {
            'symbol': request.symbol,
            'quantity': request.quantity,
            'price': request.price,
            'side': request.side,
            **result
        }
    except Exception as e:
        logger.error(f"计算费用失败: {e}")
        raise HTTPException(400, str(e))


@router.post("/margin/calculate", summary="计算期货保证金")
async def calculate_margin(
    request: MarginCalculateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    计算期货保证金

    Args:
        request: 保证金计算请求

    Returns:
        保证金信息
    """
    try:
        result = fee_calculator.calculate_futures_cost(
            request.symbol,
            request.quantity,
            request.price
        )
        return {
            'symbol': request.symbol,
            'quantity': request.quantity,
            'price': request.price,
            **result
        }
    except Exception as e:
        logger.error(f"计算保证金失败: {e}")
        raise HTTPException(400, str(e))


@router.get("/config/{symbol}", summary="获取费用配置")
async def get_fee_config(
    symbol: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取品种的费用配置

    Args:
        symbol: 品种代码

    Returns:
        费用配置信息
    """
    try:
        if '.' not in symbol:
            raise HTTPException(400, "无效的品种代码")

        exchange = symbol.split('.')[1].upper()
        futures_exchanges = ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']

        if exchange in futures_exchanges:
            # 期货配置
            config = fee_calculator.futures_manager.get_config(symbol)
            if config:
                return {
                    'symbol': symbol,
                    'type': 'futures',
                    'margin_rate': config.get('margin_rate', 0.10),
                    'fee_type': config.get('fee_type', 0),
                    'fee_rate': config.get('fee_rate', 0),
                    'tick_size': config.get('tick_size', 1.0),
                    'contract_multiplier': fee_calculator.futures_manager.get_contract_multiplier(symbol)
                }
            else:
                return {
                    'symbol': symbol,
                    'type': 'futures',
                    'margin_rate': 0.10,
                    'fee_type': 0,
                    'fee_rate': 5.0,
                    'tick_size': 1.0,
                    'contract_multiplier': 10,
                    'note': '使用默认配置'
                }
        else:
            # 股票配置
            stock_config = fee_calculator.stock_fee_config.get(exchange, fee_calculator.stock_fee_config['SH'])
            return {
                'symbol': symbol,
                'type': 'stock',
                'commission_rate': stock_config.get('commission_rate', 0.00025),
                'commission_min': stock_config.get('commission_min', 5.0),
                'stamp_tax_rate': stock_config.get('stamp_tax_rate', 0.001),
                'transfer_fee_rate': stock_config.get('transfer_fee_rate', 0.00002)
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取费用配置失败: {e}")
        raise HTTPException(500, str(e))