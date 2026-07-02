#!/usr/bin/env python3
"""
AKShare - 全市场实时行情

依赖:
    pip install akshare>=1.18.64

支持:
    市场: stock(股票), future(期货), index(指数), fund(基金)

特点:
    - 免费开源，覆盖全品种
    - 股票全市场行情有30秒缓存
    - 多数据源自动降级
"""

import time as _time
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd

from agiquant_data.models import Quote, _dec, ZERO

__all__ = ["get_realtime_akshare", "get_realtime_batch_akshare"]

# ==================== 安全导入 ====================

try:
    import akshare as ak

    _AK_AVAILABLE = True
except ImportError:
    ak = None
    _AK_AVAILABLE = False

# ==================== 股票行情缓存 ====================

_spot_cache: Optional[pd.DataFrame] = None
_spot_cache_time: float = 0
_CACHE_TTL: float = 30.0


def _get_cached_spot() -> Optional[pd.DataFrame]:
    """获取缓存的全市场股票行情"""
    global _spot_cache, _spot_cache_time
    if _spot_cache is not None and (_time.time() - _spot_cache_time) < _CACHE_TTL:
        return _spot_cache

    try:
        df = ak.stock_zh_a_spot()
        if df is not None and not df.empty:
            _spot_cache = df
            _spot_cache_time = _time.time()
            return df
    except Exception:
        pass
    return None


# ==================== 符号解析 ====================


def _parse_symbol(symbol: str) -> tuple:
    """解析品种代码为 (code, exchange, market)"""
    if "." in symbol:
        code, exchange = symbol.split(".", 1)
        exchange = exchange.upper()
    else:
        code = symbol.strip()
        exchange = None

    # 推断市场
    if exchange in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
        market = "stock"
    elif exchange in ("SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"):
        market = "future"
    elif exchange in ("IDX", "INDEX"):
        market = "index"
    elif not exchange and code.replace("zs_", "").startswith(("00", "39", "89")):
        market = "index"
    elif not exchange and len(code) <= 6 and not all(c.isalpha() for c in code):
        market = "stock"
    else:
        market = "future"

    return code.strip(), exchange, market


# ==================== 各市场行情获取 ====================


def _fetch_stock_realtime(code: str) -> Optional[Dict]:
    """股票实时行情"""
    df = _get_cached_spot()
    if df is None:
        return None

    # 匹配代码（支持纯数字和带前缀）
    tick = df[df["代码"] == code]
    if tick.empty:
        # 尝试带交易所前缀
        for prefix in ["sh", "sz", "bj"]:
            tick = df[df["代码"] == f"{prefix}{code}"]
            if not tick.empty:
                break
    if tick.empty:
        tick = df[df["代码"].str.contains(code, na=False)]

    if tick.empty:
        return None

    row = tick.iloc[0]
    return {
        "last_price": float(row.get("最新价", 0)),
        "open": float(row.get("今开", 0)),
        "high": float(row.get("最高", 0)),
        "low": float(row.get("最低", 0)),
        "volume": int(float(row.get("成交量", 0))),
        "amount": float(row.get("成交额", 0)),
        "change_pct": float(row.get("涨跌幅", 0)),
        "change": float(row.get("涨跌额", 0)),
        "bid_price": float(row.get("买入", 0)),
        "ask_price": float(row.get("卖出", 0)),
        "pre_close": float(row.get("昨收", 0)),
        "pe": float(row.get("市盈率", 0) or 0),
        "pb": float(row.get("市净率", 0) or 0),
    }


def _fetch_index_realtime(code: str) -> Optional[Dict]:
    """指数实时行情"""
    try:
        df = ak.stock_zh_index_spot()
        if df is not None and not df.empty:
            tick = df[df["代码"] == code]
            if tick.empty:
                tick = df[df["名称"] == code]
            if tick.empty:
                tick = df[df["代码"].str.contains(code, na=False)]
            if not tick.empty:
                row = tick.iloc[0]
                return {
                    "last_price": float(row.get("最新价", 0)),
                    "open": float(row.get("今开", 0)),
                    "high": float(row.get("最高", 0)),
                    "low": float(row.get("最低", 0)),
                    "volume": int(float(row.get("成交量", 0))),
                    "amount": float(row.get("成交额", 0)),
                    "change_pct": float(row.get("涨跌幅", 0)),
                    "change": float(row.get("涨跌额", 0)),
                    "pre_close": float(row.get("昨收", 0)),
                }
    except Exception:
        pass
    return None


def _fetch_future_realtime(code: str) -> Optional[Dict]:
    """期货实时行情"""
    try:
        df = ak.futures_zh_realtime(symbol=code)
        if df is not None and not df.empty:
            row = df.iloc[0]
            return {
                "last_price": float(row.get("最新价", 0)),
                "open": float(row.get("今开盘", 0)),
                "high": float(row.get("最高价", 0)),
                "low": float(row.get("最低价", 0)),
                "volume": int(float(row.get("成交量", 0))),
                "open_interest": int(float(row.get("持仓量", 0))),
                "bid_price": float(row.get("买一价", 0)),
                "ask_price": float(row.get("卖一价", 0)),
                "pre_close": float(row.get("昨结算", 0)),
                "change_pct": float(row.get("涨跌幅", 0)),
                "change": float(row.get("涨跌额", 0)),
            }
    except Exception:
        pass

    # 回退到日线最后一条
    try:
        df = ak.futures_main_sina(symbol=code)
        if df is not None and not df.empty:
            last = df.iloc[-1]
            return {
                "last_price": float(last.get("close", 0)),
                "open": float(last.get("open", 0)),
                "high": float(last.get("high", 0)),
                "low": float(last.get("low", 0)),
                "volume": int(float(last.get("volume", 0))),
                "pre_close": float(last.get("pre_close", 0) or last.get("close", 0)),
            }
    except Exception:
        pass

    return None


# ==================== 公共接口 ====================


def get_realtime_akshare(symbol: str, market: Optional[str] = None) -> Optional[Quote]:
    """
    获取单个品种实时行情。

    Args:
        symbol: 证券代码 "000001.SZ", "jm2609.DCE", "000001" 等
        market: 可选，指定市场类型 stock/future/index

    Returns:
        Quote 或 None

    Examples:
        >>> q = get_realtime_akshare("000001.SZ")
        >>> q = get_realtime_akshare("jm2609", market="future")
    """
    result = get_realtime_batch_akshare([symbol], market)
    return result.get(symbol.strip()) if result else None


def get_realtime_batch_akshare(
    symbols: List[str], market: Optional[str] = None
) -> Dict[str, Quote]:
    """
    批量获取实时行情。

    Args:
        symbols: 证券代码列表
        market: 可选，指定市场类型（统一该批次的市场，加速查询）

    Returns:
        {原始symbol: Quote} 字典

    Examples:
        >>> quotes = get_realtime_batch_akshare(["000001", "600000"])
        >>> for sym, q in quotes.items():
        ...     print(sym, q.last_price)
    """
    if not _AK_AVAILABLE:
        raise ImportError("akshare 未安装，请执行: pip install akshare")

    if not symbols:
        return {}

    result = {}

    for sym in symbols:
        sym = sym.strip()
        if not sym:
            continue

        code, exchange, auto_market = _parse_symbol(sym)
        mkt = market or auto_market

        try:
            data = None
            if mkt == "stock" or mkt == "fund":
                data = _fetch_stock_realtime(code)
            elif mkt == "index":
                data = _fetch_index_realtime(code)
            elif mkt == "future":
                data = _fetch_future_realtime(code)

            if data:
                q = Quote()
                q.symbol = sym
                q.market = mkt
                q.timestamp = datetime.now()

                q.last_price = _dec(data.get("last_price", 0))
                q.open = _dec(data.get("open", 0))
                q.high = _dec(data.get("high", 0))
                q.low = _dec(data.get("low", 0))
                q.close = _dec(data.get("last_price", 0))
                q.pre_close = _dec(data.get("pre_close", 0))
                q.volume = _dec(data.get("volume", 0), 0)
                q.amount = _dec(data.get("amount", 0))
                q.change_pct = _dec(data.get("change_pct", 0))
                q.open_interest = _dec(data.get("open_interest", 0), 0)
                q.bid_price = _dec(data.get("bid_price", 0))
                q.ask_price = _dec(data.get("ask_price", 0))
                q.pe = _dec(data.get("pe", 0))
                q.pb = _dec(data.get("pb", 0))

                result[sym] = q

        except Exception:
            result[sym] = None

    return result
