#!/usr/bin/env python3
"""
实时行情统一入口

提供按市场和数据源自动路由的实时行情查询接口。

数据源支持矩阵:
┌──────────┬─────┬───────┬──────┬──────┬────────────────────────┐
│ source   │期货 │ 股票  │ 基金 │ 指数 │ 说明                    │
├──────────┼─────┼───────┼──────┼──────┼────────────────────────┤
│ sina     │  ✓  │   -   │  -  │  -  │ 新浪期货（最稳定）      │
│ tencent  │  -  │  ✓   │  ✓  │  -  │ 腾讯证券（数据最全）    │
│ sohu     │  -  │   -   │  -  │  ✓  │ 搜狐指数（带缓存）      │
│ akshare  │  ✓  │  ✓   │  ✓  │  ✓  │ 全市场覆盖             │
│ tqsdk    │  ✓  │   -   │  -  │  -  │ 天勤期货（需认证）      │
└──────────┴─────┴───────┴──────┴──────┴────────────────────────┘

使用示例:
    from agiquant_data.realtime import (
        get_realtime_quote,
        get_stock_realtime, get_future_realtime, get_index_realtime,
    )

    # 期货实时行情（新浪）
    quotes = get_future_realtime(["jm2609", "rb2605"])

    # 股票实时行情（腾讯）
    quotes = get_stock_realtime(["000001.SZ", "600000.SH"])

    # 指数实时行情（搜狐）
    quotes = get_index_realtime(["zs_000001", "zs_399001"])

    # 期货实时行情（tqsdk，需认证）
    quotes = get_realtime_quote(
        ["jm2609.DCE", "rb2605.SHFE"],
        market="future", source="tqsdk",
        username="user", password="pass",
    )
"""

from typing import Dict, List, Optional

from agiquant_data.models import Quote

from agiquant_data.realtime.sina_futures import (
    get_future_realtime_sina,
    get_future_realtime_batch,
)
from agiquant_data.realtime.tencent_stock import (
    get_stock_realtime_tencent,
    get_stock_realtime_batch,
)
from agiquant_data.realtime.sohu_index import (
    get_index_realtime_sohu,
    get_all_index_realtime_sohu,
)
from agiquant_data.realtime.akshare_realtime import (
    get_realtime_akshare,
    get_realtime_batch_akshare,
)
from agiquant_data.realtime.tqsdk_realtime import (
    get_tqsdk_realtime,
    get_tqsdk_realtime_batch,
    TqSdkRealtimeClient,
)

__all__ = [
    "get_realtime_quote",
    "get_future_realtime",
    "get_stock_realtime",
    "get_index_realtime",
    "get_fund_realtime",
    # 底层直接调用
    "get_future_realtime_sina",
    "get_future_realtime_batch",
    "get_stock_realtime_tencent",
    "get_stock_realtime_batch",
    "get_index_realtime_sohu",
    "get_all_index_realtime_sohu",
    "get_realtime_akshare",
    "get_realtime_batch_akshare",
    "get_tqsdk_realtime",
    "get_tqsdk_realtime_batch",
    "TqSdkRealtimeClient",
]

# 各市场默认实时行情数据源
_REALTIME_DEFAULT = {
    "future": "sina",
    "stock": "tencent",
    "fund": "tencent",
    "index": "sohu",
}


# ==================== 统一接口 ====================


def get_realtime_quote(
    symbols: List[str],
    market: str = "stock",
    source: Optional[str] = None,
    **kwargs,
) -> Dict[str, Quote]:
    """
    统一实时行情查询接口。

    Args:
        symbols: 证券代码列表
        market: 市场类型 stock / future / index / fund
        source: 数据源 sina / tencent / sohu / akshare / tqsdk (None=自动选择)
        **kwargs: 数据源专用参数
            - tqsdk: username, password, sim_mode, timeout, account_id

    Returns:
        {symbol: Quote} 字典，获取失败时为 None

    Raises:
        ValueError: 市场/数据源组合不支持

    Examples:
        >>> # 期货
        >>> quotes = get_realtime_quote(["jm2609", "rb2605"], market="future")
        >>> # 股票
        >>> quotes = get_realtime_quote(["000001.SZ", "600000.SH"], market="stock")
        >>> # 指数（搜狐一次获取全部，然后筛选）
        >>> quotes = get_realtime_quote(["zs_000001"], market="index")
        >>> # tqsdk 期货实时行情（需认证）
        >>> quotes = get_realtime_quote(
        ...     ["jm2609.DCE"], market="future", source="tqsdk",
        ...     username="user", password="pass",
        ... )
    """
    if source is None:
        source = _REALTIME_DEFAULT.get(market, "akshare")

    if source not in ("sina", "tencent", "sohu", "akshare", "tqsdk"):
        raise ValueError(f"不支持的数据源: {source}，可选: sina/tencent/sohu/akshare/tqsdk")

    if source == "sina" and market != "future":
        raise ValueError(f"sina 仅支持 future 市场的实时行情")
    if source == "tencent" and market not in ("stock", "fund"):
        raise ValueError(f"tencent 仅支持 stock/fund 市场的实时行情")
    if source == "sohu" and market != "index":
        raise ValueError(f"sohu 仅支持 index 市场的实时行情")
    if source == "tqsdk" and market != "future":
        raise ValueError(f"tqsdk 仅支持 future 市场的实时行情")

    if source == "sina":
        return get_future_realtime_batch(symbols)
    elif source == "tencent":
        return get_stock_realtime_batch(symbols)
    elif source == "sohu":
        all_quotes = get_all_index_realtime_sohu()
        result = {}
        for sym in symbols:
            s = sym.strip()
            result[s] = all_quotes.get(s) or all_quotes.get(s.replace("zs_", ""))
        return result
    elif source == "akshare":
        return get_realtime_batch_akshare(symbols, market)
    elif source == "tqsdk":
        tqsdk_kwargs = {
            k: kwargs[k]
            for k in ("username", "password", "sim_mode", "timeout", "account_id")
            if k in kwargs
        }
        return get_tqsdk_realtime(symbols, **tqsdk_kwargs)
    else:
        return {}


# ==================== 便捷函数 ====================


def get_future_realtime(symbols: List[str]) -> Dict[str, Quote]:
    """
    获取期货实时行情（默认新浪）。

    Args:
        symbols: 合约代码列表 ["jm2609", "rb2605.SHFE"]

    Returns:
        {symbol: Quote} 字典

    Examples:
        >>> quotes = get_future_realtime(["jm2609", "rb2605", "au2404.shfe"])
        >>> for sym, q in quotes.items():
        ...     if q:
        ...         print(f"{sym}: {q.last_price}")
    """
    return get_realtime_quote(symbols, market="future", source="sina")


def get_stock_realtime(symbols: List[str]) -> Dict[str, Quote]:
    """
    获取股票/基金实时行情（默认腾讯）。

    Args:
        symbols: 证券代码 ["000001.SZ", "600000.SH", "159919"]

    Returns:
        {symbol: Quote} 字典

    Examples:
        >>> quotes = get_stock_realtime(["000001.SZ", "600000.SH"])
        >>> for sym, q in quotes.items():
        ...     if q:
        ...         print(f"{sym}: {q.last_price} ({q.change_pct:.2f}%)")
    """
    return get_realtime_quote(symbols, market="stock", source="tencent")


def get_index_realtime(symbols: List[str]) -> Dict[str, Quote]:
    """
    获取指数实时行情（默认搜狐）。

    Args:
        symbols: 指数代码 ["zs_000001", "zs_399001", "zs_399006"]

    Returns:
        {symbol: Quote} 字典

    Examples:
        >>> quotes = get_index_realtime(["zs_000001"])
        >>> for sym, q in quotes.items():
        ...     if q:
        ...         print(f"{q.name}: {q.last_price} ({q.change_pct:.2f}%)")
    """
    return get_realtime_quote(symbols, market="index", source="sohu")


def get_fund_realtime(symbols: List[str]) -> Dict[str, Quote]:
    """
    获取基金/ETF实时行情（默认腾讯）。

    Args:
        symbols: ["159919", "510050", "513100"]

    Returns:
        {symbol: Quote} 字典
    """
    return get_realtime_quote(symbols, market="fund", source="tencent")
