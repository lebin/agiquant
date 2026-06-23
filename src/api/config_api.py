#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/config_api.py

"""
配置管理 API

功能：
1. 获取所有数据源/交易接口信息
2. 获取/设置品种的数据源
3. 获取/设置品种的交易接口

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 ConfigCenter 进行配置管理
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.config.config_center import ConfigCenter
from src.core.utils.logger import logger

router = APIRouter()


def get_config_center():
    """获取配置中心实例（按需创建）"""
    return ConfigCenter()


class SourceUpdateRequest(BaseModel):
    """数据源/交易接口更新请求"""
    source_name: str


@router.get("/sources")
async def get_all_sources():
    """获取所有数据源和交易接口信息"""
    return get_config_center().get_all_sources()


@router.get("/data_source/{symbol}")
async def get_data_source(symbol: str):
    """获取指定品种的当前数据源"""
    return {'symbol': symbol, 'source': get_config_center().get_data_source(symbol)}


@router.post("/data_source/{symbol}")
async def set_data_source(symbol: str, request: SourceUpdateRequest):
    """设置指定品种的数据源"""
    try:
        get_config_center().set_data_source(symbol, request.source_name)
        return {'status': 'success', 'symbol': symbol, 'source': request.source_name}
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/trading_source/{symbol}")
async def get_trading_source(symbol: str):
    """获取指定品种的当前交易接口"""
    return {'symbol': symbol, 'source': get_config_center().get_trading_source(symbol)}


@router.post("/trading_source/{symbol}")
async def set_trading_source(symbol: str, request: SourceUpdateRequest):
    """设置指定品种的交易接口"""
    try:
        get_config_center().set_trading_source(symbol, request.source_name)
        return {'status': 'success', 'symbol': symbol, 'source': request.source_name}
    except Exception as e:
        raise HTTPException(400, str(e))