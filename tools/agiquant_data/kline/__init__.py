#!/usr/bin/env python3
"""
K线数据统一入口

提供按市场和数据源自动路由的K线查询接口。

数据源支持矩阵:
┌──────────┬─────┬───────┬──────┬──────┬──────────────────────────┐
│ source   │期货 │ 股票  │ 基金 │ 指数 │ 支持频率                  │
├──────────┼─────┼───────┼──────┼──────┼──────────────────────────┤
│ sina     │  -  │  ✓   │  ✓  │  ✓  │ 1d/1w/1M/1h/30m/15m/5m/1m│
│ akshare  │  ✓  │  ✓   │  ✓  │  ✓  │ 1d/1w/1M + 股票分钟线    │
│ sohu_his │  -  │  ✓   │  ✓  │  -  │ 1d (历史日线)             │
│ exchange │  ✓  │  -   │  -  │  -  │ 1d (交易所官网)           │
│ tqsdk    │  ✓  │  -   │  -  │  -  │ tick/1m/5m/15m/30m/1h/2h/ │
│          │     │       │      │      │ 4h/8h/12h/1d (需认证)   │
└──────────┴─────┴───────┴──────┴──────┴──────────────────────────┘

使用示例:
    from agiquant_data.kline import get_kline, get_stock_kline, get_future_kline

    # 股票日线（新浪，支持多周期）
    df = get_kline("000001", market="stock", frequency="1d", source="sina")

    # 期货日线（AKShare）
    df = get_kline("jm2609.DCE", market="future", frequency="1d", source="akshare")

    # 股票日线（搜狐历史）
    df = get_kline("000001", market="stock", frequency="1d", source="sohu_his")

    # 期货日线（交易所官网）
    df = get_kline("dce", market="future", frequency="1d", source="exchange")

    # 便捷函数
    df = get_stock_kline("000001", frequency="1d")       # 默认 sina
    df = get_future_kline("jm2609.DCE", frequency="1d")  # 默认 akshare
    df = get_index_kline("000001")                        # 默认 sina
"""

from typing import Optional

import pandas as pd

from agiquant_data.kline.sina_kline import get_sina_kline
from agiquant_data.kline.akshare_kline import get_akshare_kline
from agiquant_data.kline.sohu_kline import get_sohu_kline
from agiquant_data.kline.exchange_kline import get_exchange_kline
from agiquant_data.kline.tqsdk_kline import get_tqsdk_kline, get_tqsdk_kline_batch

__all__ = [
    "get_kline",
    "get_future_kline",
    "get_stock_kline",
    "get_index_kline",
    "get_fund_kline",
    "get_sina_kline",
    "get_akshare_kline",
    "get_sohu_kline",
    "get_exchange_kline",
    "get_tqsdk_kline",
    "get_tqsdk_kline_batch",
    "SUPPORTED_SOURCES",
    "MARKET_DEFAULT_SOURCE",
]

# 支持的数据源
SUPPORTED_SOURCES = ("sina", "akshare", "sohu_his", "exchange", "tqsdk")

# 各市场默认数据源
MARKET_DEFAULT_SOURCE = {
    "stock": "sina",
    "future": "akshare",
    "index": "sina",
    "fund": "sina",
}

# 数据源→市场→频率支持表
_SOURCE_CAPABILITY = {
    "sina": {
        "stock": ("1d", "1w", "1M", "1h", "60m", "30m", "15m", "5m", "1m"),
        "index": ("1d", "1w", "1M", "1h", "60m", "30m", "15m", "5m", "1m"),
        "fund": ("1d", "1w", "1M", "1h", "60m", "30m", "15m", "5m", "1m"),
        "future": (),
    },
    "akshare": {
        "stock": ("1d", "1w", "1M"),
        "future": ("1d",),
        "index": ("1d", "1w", "1M"),
        "fund": ("1d", "1w", "1M"),
    },
    "sohu_his": {
        "stock": ("1d",),
        "fund": ("1d",),
        "future": (),
        "index": (),
    },
    "exchange": {
        "future": ("1d",),
        "stock": (),
        "fund": (),
        "index": (),
    },
    "tqsdk": {
        "future": ("tick", "1m", "5m", "15m", "30m", "1h", "2h", "4h", "8h", "12h", "1d"),
        "stock": (),
        "fund": (),
        "index": (),
    },
}


def _validate_market_freq(market: str, frequency: str, source: str):
    """验证市场/频率组合是否被数据源支持"""
    if market not in ("stock", "future", "index", "fund"):
        raise ValueError(f"不支持的市场类型: {market}，可选: stock/future/index/fund")

    freqs = _SOURCE_CAPABILITY.get(source, {}).get(market, ())
    if frequency not in freqs:
        raise ValueError(
            f"数据源 '{source}' 不支持 {market} 的 {frequency} 频率，"
            f"支持: {freqs if freqs else '无'}"
        )


# ==================== 统一接口 ====================


def get_kline(
    symbol: str,
    market: str = "stock",
    frequency: str = "1d",
    source: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    统一K线查询接口 - 自动按市场+数据源路由。

    Args:
        symbol: 证券代码，格式取决于市场和数据源:
            - 股票: "000001", "600000.SH", "000001.SZ"
            - 期货: "jm2609", "rb2605.SHFE", "jm2609.DCE"
            - 指数: "000001", "399001"
            - 基金: "159919"
            - exchange数据源时传交易所代码: "dce"/"shfe"...
        market: 市场类型 stock / future / index / fund
        frequency: K线周期 1d / 1w / 1M / 1h / 30m / 15m / 5m / 1m
        source: 数据源 sina / akshare / sohu_his / exchange / tqsdk (None=自动选择默认)
        start_date: 起始日期 "YYYYMMDD"
        end_date: 结束日期 "YYYYMMDD"
        **kwargs: 数据源专用参数 (tqsdk: username, password, sim_mode, data_length, account_id)

    Returns:
        pd.DataFrame，datetime索引，OHLCV标准列

    Raises:
        ValueError: 市场/频率/数据源组合不支持

    Examples:
        >>> df = get_kline("000001", market="stock", frequency="1d")
        >>> df = get_kline("jm2609.DCE", market="future", source="akshare")
        >>> df = get_kline("dce", market="future", source="exchange",
        ...                start_date="20260701", end_date="20260701")
        >>> # tqsdk 期货K线（需认证）
        >>> df = get_kline("jm2609.DCE", market="future", source="tqsdk",
        ...                frequency="1d", username="user", password="pass")
    """
    if source is None:
        source = MARKET_DEFAULT_SOURCE.get(market, "sina")

    if source not in SUPPORTED_SOURCES:
        raise ValueError(
            f"不支持的数据源: {source}，可选: {', '.join(SUPPORTED_SOURCES)}"
        )

    _validate_market_freq(market, frequency, source)

    if source == "sina":
        return get_sina_kline(symbol, market, frequency, start_date, end_date)
    elif source == "akshare":
        return get_akshare_kline(symbol, market, frequency, start_date, end_date)
    elif source == "sohu_his":
        return get_sohu_kline(symbol, market, start_date, end_date)
    elif source == "exchange":
        return get_exchange_kline(symbol, date_str=start_date)
    elif source == "tqsdk":
        # 提取 tqsdk 专用参数
        tqsdk_kwargs = {
            k: kwargs[k]
            for k in ("username", "password", "sim_mode", "data_length", "account_id")
            if k in kwargs
        }
        return get_tqsdk_kline(symbol, frequency=frequency, **tqsdk_kwargs)
    else:
        return _empty_df()


# ==================== 便捷函数 ====================


def get_stock_kline(
    symbol: str,
    frequency: str = "1d",
    source: str = "sina",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """获取股票K线数据"""
    return get_kline(symbol, "stock", frequency, source, start_date, end_date)


def get_future_kline(
    symbol: str,
    frequency: str = "1d",
    source: str = "akshare",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    获取期货K线数据

    Args:
        symbol: 合约代码 "jm2609", "rb2605.SHFE", "jm2609.DCE"
        frequency: K线周期 1d (akshare/exchange/tqsdk均支持)
        source: akshare / exchange / tqsdk
        start_date: 起始日期 (exchange时必填)
        **kwargs: tqsdk专用: username, password, sim_mode, data_length, account_id

    Examples:
        >>> df = get_future_kline("jm2609.DCE")                        # akshare, 免认证
        >>> df = get_future_kline("jm2609.DCE", source="tqsdk",       # tqsdk, 需认证
        ...                       username="user", password="pass")
    """
    return get_kline(symbol, "future", frequency, source, start_date, end_date, **kwargs)


def get_index_kline(
    symbol: str,
    frequency: str = "1d",
    source: str = "sina",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """获取指数K线数据"""
    return get_kline(symbol, "index", frequency, source, start_date, end_date)


def get_fund_kline(
    symbol: str,
    frequency: str = "1d",
    source: str = "sina",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """获取基金/ETF K线数据"""
    return get_kline(symbol, "fund", frequency, source, start_date, end_date)


def _empty_df() -> pd.DataFrame:
    return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "amount"])
