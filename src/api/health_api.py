#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/health_api.py

"""
系统健康检查 API

功能：
1. 系统整体健康检查
2. 各组件状态检查
3. 数据库连接检查
4. WebSocket状态检查
5. 数据源状态检查
6. 交易接口状态检查

设计原则：
- 不依赖任何第三方数据源 SDK
- 返回详细的组件状态
- 支持监控系统集成
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from datetime import datetime
import time
from src.core.storage.database import db_manager
from src.core.data.data_source_factory import data_source_factory
from src.core.execution.executor_factory import executor_factory
from src.core.utils.logger import logger
from src.api.dependencies import get_current_user, require_permission, require_permission
from sqlalchemy import text

router = APIRouter()


# ============================================================
# API 接口
# ============================================================

@router.get("/", summary="系统健康检查")
async def health_check():
    """
    系统整体健康检查（公开接口）

    Returns:
        {
            status: healthy / degraded / unhealthy,
            version: 系统版本,
            timestamp: 检查时间,
            components: {组件状态}
        }
    """
    components = {}

    # 1. 检查数据库
    try:
        start = time.time()
        db_manager.fetch_one(text("SELECT 1"))
        latency = (time.time() - start) * 1000
        components["database"] = {
            "status": "healthy",
            "latency_ms": round(latency, 2),
            "message": "连接正常"
        }
    except Exception as e:
        components["database"] = {
            "status": "unhealthy",
            "latency_ms": 0,
            "message": str(e)
        }

    # 2. 检查WebSocket
    try:
        from src.api.ws_market_api import _clients, _subscribers
        components["websocket"] = {
            "status": "healthy",
            "clients": len(_clients),
            "subscribed_symbols": len(_subscribers)
        }
    except Exception as e:
        components["websocket"] = {
            "status": "degraded",
            "message": str(e)
        }

    # 3. 检查数据源
    try:
        available = data_source_factory.get_all_available_sources()
        connected = sum(1 for v in available.values() if v)
        components["data_sources"] = {
            "status": "healthy" if connected > 0 else "degraded",
            "available": len(available),
            "connected": connected
        }
    except Exception as e:
        components["data_sources"] = {
            "status": "degraded",
            "message": str(e)
        }

    # 4. 检查交易接口
    try:
        available = executor_factory.get_all_available_executors()
        components["trading_interfaces"] = {
            "status": "healthy",
            "available": len(available)
        }
    except Exception as e:
        components["trading_interfaces"] = {
            "status": "degraded",
            "message": str(e)
        }

    # 判断整体状态
    status = "healthy"
    for name, comp in components.items():
        if comp.get("status") == "unhealthy":
            status = "unhealthy"
            break
        elif comp.get("status") == "degraded" and status == "healthy":
            status = "degraded"

    return {
        "status": status,
        "version": "5.3.0",
        "timestamp": datetime.now().isoformat(),
        "components": components
    }


@router.get("/components", summary="获取组件状态")
async def get_component_status(
    current_user: dict = Depends(require_permission("system:read"))
):
    """
    获取详细组件状态（需要认证）

    Returns:
        所有组件的详细状态
    """
    result = await health_check()
    return result


@router.get("/database", summary="数据库健康检查")
async def check_database(
    current_user: dict = Depends(require_permission("system:read"))
):
    """检查数据库连接状态"""
    try:
        start = time.time()
        db_manager.fetch_one(text("SELECT 1"))
        latency = (time.time() - start) * 1000

        return {
            "status": "healthy",
            "latency_ms": round(latency, 2),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"数据库健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@router.get("/data-sources", summary="数据源健康检查")
async def check_data_sources(
    current_user: dict = Depends(require_permission("system:read"))
):
    """检查所有数据源状态"""
    try:
        available = data_source_factory.get_all_available_sources()
        return {
            "status": "healthy" if any(available.values()) else "degraded",
            "sources": available,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"数据源健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@router.get("/trading-interfaces", summary="交易接口健康检查")
async def check_trading_interfaces(
    current_user: dict = Depends(require_permission("system:read"))
):
    """检查所有交易接口状态"""
    try:
        available = executor_factory.get_all_available_executors()
        return {
            "status": "healthy",
            "interfaces": available,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"交易接口健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }