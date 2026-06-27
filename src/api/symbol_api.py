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
5. 获取品种统计信息
6. 刷新品种注册表

设计原则：
- 使用 SymbolManager 和 SymbolRegistry 进行品种管理
- 支持多数据源代码格式转换
- 品种列表支持分页和搜索
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from src.core.utils.symbol_manager import SymbolManager
from src.core.utils.symbol_registry import symbol_registry
from src.core.utils.logger import logger

router = APIRouter()


# ============================================================
# 初始化
# ============================================================

symbol_manager = SymbolManager()


# ============================================================
# API 接口
# ============================================================

@router.get("/parse/{symbol}")
async def parse_symbol(symbol: str):
    """
    解析内部代码，返回品种详细信息

    Args:
        symbol: 内部代码（如 'rb2501.SHFE', '000001.SZ'）

    Returns:
        {
            code: 代码,
            exchange: 交易所,
            full_symbol: 完整代码,
            type: 品种类型 (stock/futures/fund/index),
            name: 品种名称,
            status: 交易状态
        }

    Raises:
        HTTPException: 400 代码格式错误
    """
    try:
        return symbol_manager.parse_symbol(symbol)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/type/{symbol}")
async def get_symbol_type(symbol: str):
    """
    获取品种类型

    Args:
        symbol: 内部代码

    Returns:
        {symbol: 代码, type: 品种类型}
    """
    try:
        return {
            'symbol': symbol,
            'type': symbol_manager.get_symbol_type(symbol)
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/convert")
async def convert_symbol(
    internal_symbol: str,
    target: str = Query(..., pattern='^(tqsdk|xtquant|vectorbt)$')
):
    """
    转换代码格式到目标数据源格式

    Args:
        internal_symbol: 内部代码
        target: 目标格式 (tqsdk/xtquant/vectorbt)

    Returns:
        {internal: 原代码, target: 目标格式, converted: 转换后代码}
    """
    try:
        if target == 'tqsdk':
            result = symbol_manager.to_tqsdk(internal_symbol)
        elif target == 'xtquant':
            result = symbol_manager.to_xtquant(internal_symbol)
        else:
            result = internal_symbol

        return {
            'internal': internal_symbol,
            'target': target,
            'converted': result
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/list")
async def list_symbols(
    keyword: Optional[str] = Query(None, description="搜索关键词（代码或名称）"),
    market: Optional[str] = Query(None, pattern='^(stock|fund|futures|index)$', description="市场类型"),
    exchange: Optional[str] = Query(None, description="交易所代码（如 DCE, SHFE, CZCE, INDEX 等）"),
    page: int = Query(1, ge=1, description="页码（从1开始）"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量（最大100）")
):
    """
    获取品种列表

    支持：
    - 按关键词搜索（代码/名称）
    - 按市场过滤
    - 按交易所过滤
    - 分页（默认20条/页）
    - 期货合约代码搜索（如 rb2501 匹配品种 rb）

    Returns:
        {
            "items": [品种信息列表],
            "total": 总数量,
            "page": 当前页码,
            "page_size": 每页数量,
            "total_pages": 总页数
        }
    """
    # 参数规范化：当通过 Django 视图直接调用时，FastAPI 依赖注入不会执行，
    # 参数可能是 Query 对象而非普通值，需要显式转换。
    keyword = keyword if isinstance(keyword, str) else (str(keyword) if keyword else None)
    market = market if isinstance(market, str) else None
    exchange = exchange if isinstance(exchange, str) else None

    try:
        results, total = symbol_registry.search(
            keyword=keyword or "",
            market=market,
            exchange=exchange,
            page=page,
            page_size=page_size
        )

        items = [r.to_dict() for r in results]

        # 对于期货品种，如果搜索关键词包含合约数字后缀，使用 resolve_symbol 展开缩写
        if keyword and len(items) > 0:
            resolved = symbol_registry.resolve_symbol(keyword)
            if resolved and resolved.get('market') == 'futures' and resolved.get('contract_code'):
                prod_code = resolved['prod_code']
                for item in items:
                    if item.get('market') == 'futures' and item.get('code', '').lower() == prod_code:
                        item['full_symbol'] = resolved['full_symbol']
                        item['code'] = resolved['contract_code']

        return {
            'items': items,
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

    支持：
    - 按代码/名称搜索
    - 期货合约代码搜索（如 rb2501 匹配品种 rb，并生成合约级 full_symbol）

    Returns:
        匹配的品种列表（最多50条）
    """
    # 参数规范化：当通过 Django 视图直接调用时，FastAPI 依赖注入不会执行
    q = q if isinstance(q, str) else str(q)
    market = market if isinstance(market, str) else None

    try:
        results, _ = symbol_registry.search(
            keyword=q,
            market=market,
            page=1,
            page_size=limit
        )

        items = [r.to_dict() for r in results]

        # 对于期货品种，如果搜索关键词包含合约数字后缀（如 rb2501, jm09），
        # 使用 resolve_symbol 自动展开缩写并生成合约级别的 full_symbol
        if q and len(items) > 0:
            resolved = symbol_registry.resolve_symbol(q)
            if resolved and resolved.get('market') == 'futures' and resolved.get('contract_code'):
                prod_code = resolved['prod_code']
                for item in items:
                    if item.get('market') == 'futures' and item.get('code', '').lower() == prod_code:
                        item['full_symbol'] = resolved['full_symbol']
                        item['code'] = resolved['contract_code']

        return {
            'items': items,
            'count': len(items),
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
    """刷新品种注册表（重新加载所有映射文件）"""
    symbol_registry.refresh()
    stats = symbol_registry.stats()
    return {
        'status': 'success',
        'message': '品种注册表已刷新',
        'stats': stats,
    }