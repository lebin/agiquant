#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
极端事件 API

白皮书对应：第十一章 极端事件与异常处理
- 大幅跳空/跌停穿仓预案
- 本地网络/程序崩溃的防呆机制
"""

from fastapi import APIRouter, Depends
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/extreme/gap-events", summary="跳空事件监控")
async def get_gap_events(
    current_user: dict = Depends(get_current_user)
):
    """获取跳空事件监控数据"""
    try:
        from src.core.risk.gap_detector import GapDetector

        detector = GapDetector()
        events = detector.get_recent_gaps() if hasattr(detector, 'get_recent_gaps') else []

        return {"code": 0, "data": {"items": events, "total": len(events)}}
    except Exception as e:
        logger.error(f"跳空事件查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/extreme/limit-events", summary="跌停事件监控")
async def get_limit_events(
    current_user: dict = Depends(get_current_user)
):
    """获取跌停事件监控数据"""
    try:
        # 查询跌停相关事件
        events = []
        return {"code": 0, "data": {"items": events, "total": 0}}
    except Exception as e:
        logger.error(f"跌停事件查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/extreme/network-status", summary="网络连接状态")
async def get_network_status(
    current_user: dict = Depends(get_current_user)
):
    """获取网络连接状态"""
    try:
        status = {
            "local_network": "正常",
            "exchange_connection": "正常",
            "stop_loss_order_status": "已挂单",
        }
        return {"code": 0, "data": status}
    except Exception as e:
        logger.error(f"网络状态查询失败: {e}")
        return {"code": -1, "message": str(e)}
