#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
策略监控 API

白皮书对应：第九章 9.2 盘中监控
- 策略运行状态
- 信号生成延迟
- 异常实例
"""

from fastapi import APIRouter, Depends
from typing import Optional
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/monitor/strategy/list", summary="策略监控列表")
async def get_strategy_monitor_list(
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取策略监控列表"""
    try:
        from src.core.strategy.plugin_loader import plugin_loader
        plugin_loader.load_plugins()
        plugins = plugin_loader.list_plugins()

        strategies = []
        for p in plugins:
            strategies.append({
                "id": p.get("id"),
                "name": p.get("name"),
                "status": p.get("status", "stopped"),
                "latency_ms": 0,
                "last_signal_time": None,
                "today_signals": 0,
                "today_pnl": 0,
                "error_msg": None,
            })

        return {"code": 0, "data": {"items": strategies, "total": len(strategies)}}
    except Exception as e:
        logger.error(f"策略监控查询失败: {e}")
        return {"code": -1, "message": str(e)}
