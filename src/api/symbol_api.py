#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
代码规范 API
"""

from fastapi import APIRouter, Query
from core.utils.symbol_manager import SymbolManager
from config.symbol_config import SymbolConfig

router = APIRouter()
symbol_manager = SymbolManager()

@router.get("/parse/{symbol}")
async def parse_symbol(symbol: str):
    """解析内部代码"""
    return symbol_manager.parse_symbol(symbol)

@router.get("/type/{symbol}")
async def get_symbol_type(symbol: str):
    """获取品种类型"""
    return {'symbol': symbol, 'type': symbol_manager.get_symbol_type(symbol)}

@router.get("/convert")
async def convert_symbol(internal_symbol: str, target: str = Query(..., regex='^(tqsdk|xtquant|vectorbt)$')):
    """转换代码格式"""
    if target == 'tqsdk':
        result = symbol_manager.to_tqsdk(internal_symbol)
    elif target == 'xtquant':
        result = symbol_manager.to_xtquant(internal_symbol)
    else:
        result = symbol_manager.parse_symbol(internal_symbol)['code']
    return {'internal': internal_symbol, 'target': target, 'converted': result}

@router.get("/list")
async def list_symbols(market: Optional[str] = Query(None, regex='^(stock|futures|fund)$')):
    """获取品种列表"""
    if market == 'futures':
        return SymbolConfig.get_futures_symbols()
    elif market == 'stock':
        return SymbolConfig.get_stock_symbols()
    elif market == 'fund':
        return SymbolConfig.get_fund_symbols()
    return list(SymbolConfig.SYMBOLS.keys())