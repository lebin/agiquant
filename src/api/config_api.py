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
- 配置持久化到 JSON 文件
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from src.config.config_center import ConfigCenter
from src.core.utils.logger import logger
from src.api.dependencies import get_current_user, require_permission, require_permission

router = APIRouter()


# ============================================================
# 数据模型
# ============================================================

class SourceUpdateRequest(BaseModel):
    """数据源/交易接口更新请求"""
    source_name: str


# ============================================================
# 辅助函数
# ============================================================

def get_config_center():
    """获取配置中心实例（按需创建）"""
    return ConfigCenter()


# ============================================================
# API 接口
# ============================================================

@router.get("/sources", summary="获取所有数据源和交易接口")
async def get_all_sources(
    current_user: dict = Depends(get_current_user)
):
    """获取所有数据源和交易接口信息"""
    return get_config_center().get_all_sources()


@router.get("/data_source/{symbol}", summary="获取品种的数据源")
async def get_data_source(
    symbol: str,
    current_user: dict = Depends(get_current_user)
):
    """获取指定品种的当前数据源"""
    return {
        'symbol': symbol,
        'source': get_config_center().get_data_source(symbol)
    }


@router.post("/data_source/{symbol}", summary="设置品种的数据源")
async def set_data_source(
    symbol: str,
    request: SourceUpdateRequest,
    current_user: dict = Depends(require_permission("config:update"))
):
    """设置指定品种的数据源"""
    try:
        get_config_center().set_data_source(symbol, request.source_name)
        logger.info(f"数据源已设置: {symbol} -> {request.source_name}, user={current_user.get('id')}")
        return {
            'status': 'success',
            'symbol': symbol,
            'source': request.source_name
        }
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/trading_source/{symbol}", summary="获取品种的交易接口")
async def get_trading_source(
    symbol: str,
    current_user: dict = Depends(get_current_user)
):
    """获取指定品种的当前交易接口"""
    return {
        'symbol': symbol,
        'source': get_config_center().get_trading_source(symbol)
    }


@router.post("/trading_source/{symbol}", summary="设置品种的交易接口")
async def set_trading_source(
    symbol: str,
    request: SourceUpdateRequest,
    current_user: dict = Depends(require_permission("config:update"))
):
    """设置指定品种的交易接口"""
    try:
        get_config_center().set_trading_source(symbol, request.source_name)
        logger.info(f"交易接口已设置: {symbol} -> {request.source_name}, user={current_user.get('id')}")
        return {
            'status': 'success',
            'symbol': symbol,
            'source': request.source_name
        }
    except Exception as e:
        raise HTTPException(400, str(e))