#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/market_api.py

"""
行情数据 API

功能：
1. K线数据查询
2. 实时行情推送（预留WebSocket）
3. 技术指标计算
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from datetime import datetime, timedelta
import random
from src.core.utils.logger import logger

router = APIRouter()


@router.get("/kline/{symbol}")
async def get_kline_data(
    symbol: str,
    period: str = Query(default="1d", description="周期：1d/1w/1M/60m/30m/15m/5m"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    limit: int = Query(default=100, ge=1, le=1000, description="返回条数")
):
    """
    获取K线数据
    
    注意：当前为模拟数据，后续需要接入真实数据源
    """
    try:
        # 设置默认日期范围
        if not end_date:
            end_dt = datetime.now()
        else:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        
        if not start_date:
            # 根据周期和limit计算开始日期
            if period in ['1d', '1w', '1M']:
                days = limit * (7 if period == '1w' else 30 if period == '1M' else 1)
            else:
                # 分钟级别
                minutes = int(period.replace('m', ''))
                days = max(30, (limit * minutes) // (24 * 60))
            start_dt = end_dt - timedelta(days=days)
        else:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        
        # 生成模拟K线数据
        kline_data = []
        current_dt = start_dt
        base_price = random.uniform(10, 100)
        
        while len(kline_data) < limit and current_dt <= end_dt:
            # 跳过周末
            if current_dt.weekday() < 5:
                change_pct = random.uniform(-0.05, 0.05)
                open_price = base_price
                close_price = base_price * (1 + change_pct)
                high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.02))
                low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.02))
                volume = random.randint(1000, 100000)
                amount = volume * (open_price + close_price) / 2
                
                kline_data.append({
                    "timestamp": current_dt.isoformat(),
                    "open": round(open_price, 2),
                    "high": round(high_price, 2),
                    "low": round(low_price, 2),
                    "close": round(close_price, 2),
                    "volume": volume,
                    "amount": round(amount, 2)
                })
                
                base_price = close_price
            
            # 根据周期增加时间
            if period == '1d':
                current_dt += timedelta(days=1)
            elif period == '1w':
                current_dt += timedelta(weeks=1)
            elif period == '1M':
                current_dt += timedelta(days=30)
            else:
                minutes = int(period.replace('m', ''))
                current_dt += timedelta(minutes=minutes)
        
        return {
            "symbol": symbol,
            "period": period,
            "count": len(kline_data),
            "data": kline_data
        }
    
    except Exception as e:
        logger.error(f"获取K线数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tick/{symbol}")
async def get_tick_data(symbol: str):
    """
    获取最新Tick数据（模拟）
    """
    return {
        "symbol": symbol,
        "timestamp": datetime.now().isoformat(),
        "price": round(random.uniform(10, 100), 2),
        "volume": random.randint(100, 10000),
        "bid_price": round(random.uniform(9.9, 99.9), 2),
        "ask_price": round(random.uniform(10.1, 100.1), 2),
        "bid_volume": random.randint(100, 5000),
        "ask_volume": random.randint(100, 5000)
    }
