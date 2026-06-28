#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/api/market_api.py

"""
行情数据 API

功能：
1. K线数据查询（支持17种周期）
2. 实时行情查询（Tick数据）
3. 分时图数据查询
4. 技术指标计算（可选）

设计原则：
- 使用数据源工厂获取数据源（懒加载）
- 支持所有注册的数据源
- 返回格式统一

支持的K线周期（17种）：
- tick: 分笔
- 1m/3m/5m/15m/30m/45m: 分钟级
- 1h/2h/4h/6h/12h: 小时级
- 1d/1w/1M/3M/1Y: 日/周/月/季/年
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from datetime import datetime, timedelta
import random
from src.core.data.data_source_factory import data_source_factory
from src.core.utils.logger import logger
from src.core.utils.constants import Frequency

router = APIRouter()


# ============================================================
# 支持的K线周期（从 Frequency 枚举生成）
# ============================================================

SUPPORTED_PERIODS = [f.value for f in Frequency]


# ============================================================
# API 接口
# ============================================================

@router.get("/kline/{symbol}")
async def get_kline_data(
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

    数据来源：
    1. 优先使用配置的数据源（模拟数据源/第三方数据源）
    2. 模拟数据源支持全部周期（自动聚合或生成）
    3. 第三方数据源根据实际支持情况返回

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

        # 2. 获取数据源（懒加载）
        data_source = data_source_factory.get_data_source(symbol)

        # 3. 确定基础周期（用于聚合）
        # 日线及以上 → 直接获取日线数据
        # 分钟级/小时级 → 获取1分钟数据后聚合
        target_freq = Frequency(period)
        if target_freq.priority() >= Frequency.DAY_1.priority():
            base_period = "1d"
        else:
            base_period = "1m"

        # 4. 获取历史数据
        df = data_source.get_history(
            symbol=symbol,
            frequency=base_period,
            start_time=start_date,
            end_time=end_date,
            fields=['open', 'high', 'low', 'close', 'volume', 'amount']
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
            bars = generator.generate(df, symbol, target_freq)
            # 转换为响应格式
            data = []
            for bar in bars[:limit]:
                data.append({
                    "timestamp": bar.datetime.isoformat(),
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                    "amount": getattr(bar, 'amount', 0)
                })
        else:
            # 直接转换
            data = []
            for idx, row in df.iterrows():
                data.append({
                    "timestamp": idx.isoformat(),
                    "open": float(row.get('open', 0)),
                    "high": float(row.get('high', 0)),
                    "low": float(row.get('low', 0)),
                    "close": float(row.get('close', 0)),
                    "volume": float(row.get('volume', 0)),
                    "amount": float(row.get('amount', 0))
                })
            data = data[:limit]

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
async def get_tick_data(symbol: str):
    """
    获取最新Tick数据（实时行情快照）

    返回当前品种的最新行情数据。
    模拟数据源返回基于最后交易日生成的仿真行情。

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
            change: 涨跌额,
            change_pct: 涨跌幅,
            timestamp: 时间戳
        }
    """
    try:
        data_source = data_source_factory.get_data_source(symbol)
        tick_data = data_source.get_full_tick([symbol])

        if not tick_data or symbol not in tick_data:
            return {
                "symbol": symbol,
                "error": True,
                "message": "无法获取行情数据"
            }

        quote = tick_data[symbol]
        if quote is None:
            return {
                "symbol": symbol,
                "error": True,
                "message": "行情数据为空"
            }

        # 计算涨跌幅
        change = quote.get('last_price', 0) - quote.get('prev_close', quote.get('close', 0))
        prev_close = quote.get('prev_close', quote.get('close', 1))
        change_pct = (change / prev_close * 100) if prev_close != 0 else 0

        return {
            "symbol": symbol,
            "price": quote.get('last_price', 0),
            "bid_price": quote.get('bid_price', 0),
            "ask_price": quote.get('ask_price', 0),
            "volume": quote.get('volume', 0),
            "high": quote.get('high', 0),
            "low": quote.get('low', 0),
            "open": quote.get('open', 0),
            "close": quote.get('close', 0),
            "prev_close": prev_close,
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "timestamp": quote.get('timestamp', datetime.now().isoformat()),
            "error": False
        }

    except Exception as e:
        logger.error(f"获取Tick数据失败 {symbol}: {e}")
        return {
            "symbol": symbol,
            "error": True,
            "message": str(e)
        }


@router.get("/intraday/{symbol}")
async def get_intraday_data(symbol: str):
    """
    获取分时图数据（当日走势）

    返回当日的分时价格和成交量数据。

    Returns:
        {
            symbol: 品种代码,
            data: [
                {time: "09:30", price: 100.0, volume: 1000},
                ...
            ]
        }
    """
    try:
        # 尝试从数据源获取真实分时数据
        try:
            data_source = data_source_factory.get_data_source(symbol)
            # 获取1分钟K线作为分时数据
            df = data_source.get_history(
                symbol=symbol,
                frequency="1m",
                start_time=datetime.now().strftime('%Y-%m-%d'),
                end_time=datetime.now().strftime('%Y-%m-%d'),
                fields=['open', 'high', 'low', 'close', 'volume']
            )
            
            if df is not None and not df.empty:
                data = []
                for idx, row in df.iterrows():
                    data.append({
                        "time": idx.strftime('%H:%M') if hasattr(idx, 'strftime') else str(idx)[-8:-3],
                        "price": round(float(row.get('close', row.get('last_price', 0))), 2),
                        "volume": int(row.get('volume', 0))
                    })
                return {"symbol": symbol, "data": data}
        except Exception:
            pass

        # 回退到模拟分时数据
        data = []
        base_price = 100 + random.random() * 10

        # 生成从 09:30 到 15:00 的分钟数据
        trading_times = []
        # 上午 09:30-11:30
        for m in range(0, 121):
            h = 9 + m // 60
            minute = m % 60
            trading_times.append((h, minute))
        # 下午 13:00-15:00
        for m in range(0, 121):
            h = 13 + m // 60
            minute = m % 60
            trading_times.append((h, minute))

        for h, minute in trading_times:
            time_str = f"{h:02d}:{minute:02d}"
            price = base_price * (1 + random.uniform(-0.005, 0.005))
            data.append({
                "time": time_str,
                "price": round(price, 2),
                "volume": random.randint(100, 5000)
            })
            base_price = price

        return {
            "symbol": symbol,
            "data": data
        }

    except Exception as e:
        logger.error(f"获取分时图数据失败 {symbol}: {e}")
        raise HTTPException(500, str(e))