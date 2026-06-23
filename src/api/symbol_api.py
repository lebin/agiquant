#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/symbol_api.py

"""
代码规范 API

功能：
1. 解析内部代码
2. 获取品种类型
3. 转换代码格式
4. 获取品种列表（支持搜索、分页、市场过滤）
"""

from fastapi import APIRouter, Query
from typing import Optional
from src.core.utils.symbol_manager import SymbolManager
from src.core.utils.symbol_registry import symbol_registry
from src.core.utils.logger import logger

router = APIRouter()
symbol_manager = SymbolManager()


@router.get("/parse/{symbol}")
async def parse_symbol(symbol: str):
    """解析内部代码"""
    try:
        return symbol_manager.parse_symbol(symbol)
    except ValueError as e:
        return {'error': str(e)}


@router.get("/type/{symbol}")
async def get_symbol_type(symbol: str):
    """获取品种类型"""
    try:
        return {'symbol': symbol, 'type': symbol_manager.get_symbol_type(symbol)}
    except ValueError as e:
        return {'error': str(e)}


@router.get("/convert")
async def convert_symbol(
    internal_symbol: str,
    target: str = Query(..., pattern='^(tqsdk|xtquant|vectorbt)$')
):
    """转换代码格式"""
    try:
        if target == 'tqsdk':
            result = symbol_manager.to_tqsdk(internal_symbol)
        elif target == 'xtquant':
            result = symbol_manager.to_xtquant(internal_symbol)
        else:
            result = internal_symbol
        return {'internal': internal_symbol, 'target': target, 'converted': result}
    except ValueError as e:
        return {'error': str(e)}


@router.get("/list")
async def list_symbols(
    keyword: Optional[str] = Query(None, description="搜索关键词（代码或名称）"),
    market: Optional[str] = Query(None, pattern='^(stock|fund|futures|index)$', description="市场类型"),
    page: int = Query(1, ge=1, description="页码（从1开始）"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量（最大100）")
):
    """
    获取品种列表

    支持：
    - 按关键词搜索（代码/名称）
    - 按市场过滤
    - 分页（默认20条/页）

    Returns:
        {
            "items": [...],
            "total": 100,
            "page": 1,
            "page_size": 20,
            "total_pages": 5
        }
    """
    try:
        results, total = symbol_registry.search(
            keyword=keyword or "",
            market=market,
            page=page,
            page_size=page_size
        )

        return {
            'items': [r.to_dict() for r in results],
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
        }

    except Exception as e:
        logger.error(f"查询品种列表失败: {e}")
        return {
            'items': [],
            'total': 0,
            'page': page,
            'page_size': page_size,
            'total_pages': 0,
            'error': str(e),
        }


@router.get("/search")
async def search_symbols(
    q: str = Query(..., description="搜索关键词"),
    market: Optional[str] = Query(None, pattern='^(stock|fund|futures|index)$'),
    limit: int = Query(10, ge=1, le=50, description="返回数量限制")
):
    """
    快速搜索品种（自动补全用）

    Returns:
        匹配的品种列表（最多50条）
    """
    try:
        results, _ = symbol_registry.search(
            keyword=q,
            market=market,
            page=1,
            page_size=limit
        )

        return {
            'items': [r.to_dict() for r in results],
            'count': len(results),
        }

    except Exception as e:
        logger.error(f"搜索品种失败: {e}")
        return {'items': [], 'count': 0, 'error': str(e)}


@router.get("/stats")
async def get_symbol_stats():
    """获取品种统计信息"""
    return symbol_registry.stats()


@router.post("/refresh")
async def refresh_symbols():
    """刷新品种注册表"""
    symbol_registry.refresh()
    stats = symbol_registry.stats()
    return {
        'status': 'success',
        'message': '品种注册表已刷新',
        'stats': stats,
    }