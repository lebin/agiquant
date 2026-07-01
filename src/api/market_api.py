#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/market_api.py

"""
行情数据 API

功能：
1. K线数据查询（支持17种周期，智能路由本地/外部数据源）
2. 实时行情查询（Tick数据）
3. 分时图数据查询（通过 akshare）

设计原则：
- 通过 market_service 共享服务层获取行情数据（复用 CLI 逻辑）
- 智能路由：日线走本地 CSV，其他频率走外部接口（tqsdk/akshare）
- 返回格式统一

支持的K线周期（17种）：
- tick: 分笔
- 1m/3m/5m/15m/30m/45m: 分钟级
- 1h/2h/4h/6h/12h: 小时级
- 1d/1w/1M/3M/1Y: 日/周/月/季/年
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
import pandas as pd
from src.core.market_service import (
    get_kline_data,
    get_batch_tick,
    get_intraday_dict,
    get_tick_data,
    normalize_kline_symbol,
)
from src.core.utils.logger import logger
from src.core.utils.constants import Frequency

router = APIRouter()


# ============================================================
# 支持的K线周期（从 Frequency 枚举生成）
# ============================================================

SUPPORTED_PERIODS = [f.value for f in Frequency]

# 日线及以上频率（可聚合的基础周期）
_DAILY_AND_ABOVE = {"1d", "1w", "1M", "3M", "1Y"}

# 数据源直接支持的分钟/小时频率（无需聚合，直接获取）
_DIRECT_FREQUENCIES = {"1m", "5m", "15m", "30m", "60m", "1h", "1d"}

# 需要从更细粒度聚合的频率 → 最近可用基础频率
_FREQ_AGGREGATION_BASE = {
    "3m": "1m",
    "45m": "15m",
    "2h": "1h",
    "4h": "1h",
    "6h": "1h",
    "12h": "1h",
}


# ============================================================
# API 接口
# ============================================================

@router.get("/kline/{symbol}")
async def get_kline_data_api(
    symbol: str,
    period: str = Query("1d", description=f"K线周期: {', '.join(SUPPORTED_PERIODS)}"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    limit: int = Query(default=500, ge=1, le=2000, description="返回条数")
):
    """
    获取K线数据

    支持17种K线周期：
    - 分笔: tick
    - 分钟: 1m, 3m, 5m, 15m, 30m, 45m
    - 小时: 1h, 2h, 4h, 6h, 12h
    - 日/周/月/季/年: 1d, 1w, 1M, 3M, 1Y

    数据来源（智能路由）：
    - 日线(1d): 优先本地 CSV → 回退 akshare
    - 周/月/季/年(1w/1M/3M/1Y): 优先本地 1d 聚合 → 回退 akshare
    - 期货分钟线: tqsdk → akshare 逐级回退
    - 股票/基金/指数分钟线: akshare

    Returns:
        {
            "symbol": 品种代码,
            "period": 周期,
            "count": 数据条数,
            "data": [{timestamp, open, high, low, close, volume, amount}]
        }
    """
    try:
        # 1. 验证周期是否合法
        if period not in SUPPORTED_PERIODS:
            raise HTTPException(
                400,
                f"不支持的周期: {period}，支持: {', '.join(SUPPORTED_PERIODS)}"
            )

        # 2. 标准化品种代码
        normalized = normalize_kline_symbol(symbol)

        # 3. 确定基础周期（用于聚合）
        target_freq = Frequency(period)
        if target_freq.priority() >= Frequency.DAY_1.priority():
            # 日线及以上 → 获取日线数据，再聚合
            base_period = "1d"
        elif period in _DIRECT_FREQUENCIES:
            # 数据源直接支持（5m/15m/30m/1h 等）→ 直接获取，无需聚合
            base_period = period
        else:
            # 需要聚合的频率（3m/45m/2h/4h 等）→ 用最近可用基础频率获取后聚合
            base_period = _FREQ_AGGREGATION_BASE.get(period, "1m")

        # 4. 通过 market_service 获取基础数据
        df = get_kline_data(
            symbol=normalized,
            frequency=base_period,
            start=start_date,
            end=end_date,
        )

        # 如果基础频率无数据且不是目标频率本身，尝试直接用目标频率获取
        if df.empty and base_period != period and period in _DIRECT_FREQUENCIES:
            df = get_kline_data(
                symbol=normalized,
                frequency=period,
                start=start_date,
                end=end_date,
            )

        if df.empty:
            return {
                "symbol": symbol,
                "period": period,
                "count": 0,
                "data": []
            }

        # 5. 如果需要聚合到目标周期
        if period != base_period:
            from src.core.backtest.bar_generator import BarGenerator
            generator = BarGenerator()
            bars = generator.generate(df, normalized, target_freq)
            data = []
            for bar in bars[-limit:]:  # 取最新的 limit 条
                item = {
                    "timestamp": bar.datetime.isoformat(),
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                    "amount": getattr(bar, 'amount', 0)
                }
                item["turnover_rate"] = getattr(bar, 'turnover_rate', 0) or 0
                item["open_interest"] = getattr(bar, 'open_interest', 0) or 0
                item["oi_change"] = getattr(bar, 'oi_change', 0) or 0
                data.append(item)
        else:
            # 直接转换
            data = []
            for idx, row in df.iterrows():
                item = {
                    "timestamp": idx.isoformat() if hasattr(idx, 'isoformat') else str(idx),
                    "open": float(row.get('open', 0)),
                    "high": float(row.get('high', 0)),
                    "low": float(row.get('low', 0)),
                    "close": float(row.get('close', 0)),
                    "volume": float(row.get('volume', 0)),
                    "amount": float(row.get('amount', 0))
                }
                # 附加可选字段：换手率、持仓量、仓差
                if 'turnover_rate' in df.columns:
                    item["turnover_rate"] = float(row.get('turnover_rate', 0) or 0)
                if 'open_interest' in df.columns:
                    item["open_interest"] = float(row.get('open_interest', 0) or 0)
                if '仓差' in df.columns:
                    item["oi_change"] = float(row.get('仓差', 0) or 0)
                data.append(item)
            data = data[-limit:]  # 取最新的 limit 条

        return {
            "symbol": symbol,
            "period": period,
            "count": len(data),
            "data": data
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取K线数据失败 {symbol}: {e}")
        raise HTTPException(500, f"获取K线数据失败: {str(e)}")


@router.get("/tick/{symbol}")
async def get_tick_data_api(symbol: str):
    """
    获取最新Tick数据（实时行情快照）

    通过 market_service 获取实时行情，智能路由选择最优数据源。

    Returns:
        {
            symbol: 品种代码,
            price: 最新价,
            bid_price: 买一价,
            ask_price: 卖一价,
            volume: 成交量,
            high: 最高价,
            low: 最低价,
            open: 开盘价,
            close: 收盘价,
            prev_close: 昨收价,
            change: 涨跌额,
            change_pct: 涨跌幅,
            timestamp: 时间戳,
            error: bool
        }
    """
    try:
        normalized = normalize_kline_symbol(symbol)
        tick_data = get_tick_data(normalized)
        # 附加品种名称
        if tick_data and not tick_data.get("error"):
            try:
                from src.core.utils.symbol_registry import symbol_registry
                info = symbol_registry.resolve_symbol(normalized)
                if info:
                    tick_data["name"] = info.get("name", "")
                    tick_data["market"] = info.get("market", "")
            except Exception:
                tick_data["name"] = ""
                tick_data["market"] = ""
        return tick_data

    except Exception as e:
        logger.error(f"获取Tick数据失败 {symbol}: {e}")
        return {
            "symbol": symbol,
            "error": True,
            "message": str(e)
        }


@router.get("/intraday/{symbol}")
async def get_intraday_data_api(symbol: str, period: str = Query("1", description="分时周期: 1/5/15/30/60 分钟")):
    """
    获取分时图数据（当日走势）

    通过 akshare stock_zh_a_minute 接口获取。

    Returns:
        {
            symbol: 品种代码,
            period: 周期,
            data: [
                {time: "09:30", price: 100.0, volume: 1000, avg_price: 99.5},
                ...
            ]
        }
    """
    try:
        normalized = normalize_kline_symbol(symbol)
        result = get_intraday_dict(normalized, period)
        return result

    except Exception as e:
        logger.error(f"获取分时图数据失败 {symbol}: {e}")
        raise HTTPException(500, str(e))
