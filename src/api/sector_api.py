#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
板块敞口 API

白皮书对应：第七章 7.4 同板块共振与备选池动态轮动
- 板块总敞口上限：母账户总权益的20%
- 备选池动态替补：按得分排序
"""

from fastapi import APIRouter, Depends
from typing import Optional
from src.api.dependencies import get_current_user
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/sector/exposure", summary="板块敞口分布")
async def get_sector_exposure(
    current_user: dict = Depends(get_current_user)
):
    """获取板块敞口分布数据"""
    try:
        from src.core.risk.sector_exposure import SectorExposureManager

        user_id = current_user.get("user_id")
        mgr = SectorExposureManager(account_equity=1_000_000)

        # 获取各板块敞口
        sectors = ["黑色", "有色", "化工", "农产品", "金融", "能源"]
        exposure_data = {}
        for sector in sectors:
            usage = mgr.get_sector_usage(sector) if hasattr(mgr, 'get_sector_usage') else 0
            exposure_data[sector] = {
                "usage_ratio": usage,
                "limit": 0.20,
                "status": "正常" if usage < 0.15 else "警告" if usage < 0.20 else "超限"
            }

        return {"code": 0, "data": exposure_data}
    except Exception as e:
        logger.error(f"板块敞口查询失败: {e}")
        return {"code": -1, "message": str(e)}


@router.get("/sector/pool", summary="备选池状态")
async def get_sector_pool(
    current_user: dict = Depends(get_current_user)
):
    """获取备选池状态"""
    try:
        from src.core.risk.reserve_pool import ReservePoolManager

        pool = ReservePoolManager()
        candidates = pool.get_candidates() if hasattr(pool, 'get_candidates') else []

        pool_data = []
        for c in candidates:
            pool_data.append({
                "symbol": c.get("symbol", ""),
                "score": c.get("score", 0),
                "profit_ratio": c.get("profit_ratio", 0),
                "pattern_score": c.get("pattern_score", 0),
                "status": c.get("status", "备选")
            })

        return {"code": 0, "data": {"items": pool_data, "total": len(pool_data)}}
    except Exception as e:
        logger.error(f"备选池查询失败: {e}")
        return {"code": -1, "message": str(e)}
