#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/config_api.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.config.config_center import ConfigCenter

router = APIRouter()
config = ConfigCenter()


class SourceUpdateRequest(BaseModel):
    source_name: str


@router.get("/sources")
async def get_all_sources():
    """获取所有数据源和交易接口信息"""
    return config.get_all_sources()


@router.get("/data_source/{symbol}")
async def get_data_source(symbol: str):
    """获取指定品种的当前数据源"""
    return {'symbol': symbol, 'source': config.get_data_source(symbol)}


@router.post("/data_source/{symbol}")
async def set_data_source(symbol: str, request: SourceUpdateRequest):
    """设置指定品种的数据源"""
    try:
        config.set_data_source(symbol, request.source_name)
        return {'status': 'success', 'symbol': symbol, 'source': request.source_name}
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/trading_source/{symbol}")
async def get_trading_source(symbol: str):
    """获取指定品种的当前交易接口"""
    return {'symbol': symbol, 'source': config.get_trading_source(symbol)}


@router.post("/trading_source/{symbol}")
async def set_trading_source(symbol: str, request: SourceUpdateRequest):
    """设置指定品种的交易接口"""
    try:
        config.set_trading_source(symbol, request.source_name)
        return {'status': 'success', 'symbol': symbol, 'source': request.source_name}
    except Exception as e:
        raise HTTPException(400, str(e))