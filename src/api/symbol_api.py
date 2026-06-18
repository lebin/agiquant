#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/symbol_api.py

from fastapi import APIRouter, Query
from typing import Optional
from src.core.utils.symbol_manager import SymbolManager
from src.config.settings import settings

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
    # 简化实现，返回预设品种列表
    symbols = {
        'futures': ['rb2401.SHFE', 'm2401.DCE', 'TA401.CZCE', 'IF2401.CFFEX'],
        'stock': ['000001.SZ', '600000.SH', '000300.SH'],
        'fund': ['510050.SH', '159919.SZ']
    }
    if market:
        return symbols.get(market, [])
    return symbols['futures'] + symbols['stock'] + symbols['fund']