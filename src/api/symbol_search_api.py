#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: symbol_search_api.py
# 相对路径: src/api/symbol_search_api.py
# 功能: 智能品种搜索API，支持模糊搜索、自动补全、数据源推荐
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
智能品种搜索 API

功能：
1. 模糊搜索：支持代码、名称搜索
2. 自动补全：返回匹配的品种列表
3. 品种解析：解析用户输入，返回标准化信息
4. 数据源推荐：根据品种推荐最佳数据源
"""

from fastapi import APIRouter, Query, Depends
from typing import Optional, List
from src.core.utils.symbol_resolver import symbol_resolver
from src.api.auth_api import get_current_user

router = APIRouter()


@router.get("/search", summary="智能品种搜索")
async def search_symbols(
    q: str = Query(..., description="搜索关键词（代码/名称）"),
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    current_user: dict = Depends(get_current_user)
):
    """
    智能品种搜索

    支持：
    - 代码搜索：jm, rb2501, 000001
    - 名称搜索：焦煤, 螺纹钢, 平安银行
    - 模糊匹配：部分代码或名称

    返回匹配的品种列表，按匹配度排序。
    """
    results = symbol_resolver.search(q, limit=limit)
    return {
        "items": results,
        "total": len(results),
        "query": q,
    }


@router.get("/resolve", summary="解析品种代码")
async def resolve_symbol(
    symbol: str = Query(..., description="品种代码或名称"),
    current_user: dict = Depends(get_current_user)
):
    """
    解析用户输入，返回标准化的品种信息

    自动处理：
    - 期货品种代码 → 主力合约代码
    - 股票/基金/指数 → 标准化代码
    - 数据源推荐
    """
    result = symbol_resolver.resolve_symbol(symbol)
    if result is None:
        return {"error": "无法解析品种", "symbol": symbol}
    return result


@router.get("/main-contract", summary="获取主力合约")
async def get_main_contract(
    prod_code: str = Query(..., description="期货品种代码（如 jm, rb）"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取期货品种的主力合约代码

    例如：jm → jm2501, rb → rb2501
    """
    main_contract = symbol_resolver.get_main_contract(prod_code)
    return {
        "prod_code": prod_code,
        "main_contract": main_contract,
    }


@router.get("/data-sources", summary="获取可用数据源")
async def get_data_sources(
    symbol: str = Query(..., description="品种代码"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取品种可用的数据源列表

    返回各数据源的可用状态
    """
    sources = symbol_resolver.get_available_data_sources(symbol)
    return {
        "symbol": symbol,
        "sources": sources,
    }
