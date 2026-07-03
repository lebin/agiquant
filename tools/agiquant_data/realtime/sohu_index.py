#!/usr/bin/env python3
"""
搜狐财经 - 指数实时行情

数据接口:
    https://q.stock.sohu.com/zs/zs-2.html

支持:
    市场: index(指数) - 上证指数、深证成指、沪深300、创业板指等

特点:
    - 免费，无需注册
    - 一次请求获取所有主要指数行情
    - 仅用标准库 urllib，零第三方SDK依赖
    - 内置60秒缓存
"""

import re
import time
from datetime import datetime
from typing import Dict, List, Optional
from urllib import request as urllib_request

from agiquant_data.models import Quote, _dec, _calc_rate, ZERO, YB

__all__ = ["get_index_realtime_sohu", "get_all_index_realtime_sohu"]

# ==================== 常量 ====================

SOUTH_QUOTE_URL = "https://q.stock.sohu.com/zs/zs-2.html"
REQUEST_TIMEOUT = 6

# 字段索引
IDX_CODE = 0
IDX_NAME = 1
IDX_PRICE = 2
IDX_TURNOVER_VOLUME = 6  # 总手
IDX_TURNOVER_AMOUNT = 7  # 成交金额（元）
IDX_LOWEST = 9
IDX_HIGHEST = 10
IDX_OPEN = 11
IDX_PRE_CLOSE = 12

# 时间正则: PEAK_ODIA(['time',['2026','06','30','15','00','55']])
_PEAK_TIME_PATTERN = re.compile(
    r"PEAK_ODIA\(\['time',\['(\d{4})','(\d{2})','(\d{2})','(\d{2})','(\d{2})','(\d{2})'\]\]\)"
)


# ==================== HTTP请求（urllib，避免requests兼容问题）====================

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")


def _http_get() -> str:
    """请求搜狐指数行情"""
    try:
        req = urllib_request.Request(
            SOUTH_QUOTE_URL,
            headers={
                "User-Agent": USER_AGENT,
                "Referer": "https://q.stock.sohu.com/",
            },
        )
        with urllib_request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status == 200:
                raw = resp.read()
                try:
                    return raw.decode("gbk")
                except UnicodeDecodeError:
                    return raw.decode("utf-8", errors="replace")
    except Exception:
        pass
    return ""


def _extract_quote_time(html: str) -> Optional[datetime]:
    """从HTML中提取行情更新时间"""
    m = _PEAK_TIME_PATTERN.search(html)
    if m:
        try:
            return datetime(*map(int, m.groups()))
        except ValueError:
            pass
    return None


# ==================== 解析 ====================


def _parse_index_quote(item: str, quote_time: Optional[datetime] = None) -> Optional[Quote]:
    """解析单条指数行情"""
    cleaned = item.replace("'", "").replace("[", "")
    d = cleaned.split(",")

    if len(d) < 13:
        return None

    q = Quote()
    q.timestamp = quote_time or datetime.now()
    q.symbol = d[IDX_CODE].strip()
    q.name = d[IDX_NAME].strip()
    q.market = "index"
    q.exchange = "IDX"

    # 价格
    q.last_price = _dec(d[IDX_PRICE])
    q.open = _dec(d[IDX_OPEN])
    q.high = _dec(d[IDX_HIGHEST])
    q.low = _dec(d[IDX_LOWEST])
    q.close = _dec(d[IDX_PRICE])
    q.pre_close = _dec(d[IDX_PRE_CLOSE])

    # 量能
    q.volume = _dec(d[IDX_TURNOVER_VOLUME], 0)
    q.amount = (_dec(d[IDX_TURNOVER_AMOUNT]) / _dec(10000)).quantize(
        _dec(1).quantize(1), 0
    )

    # 衍生字段
    q.change_pct = _calc_rate(q.close - q.pre_close, q.pre_close) * YB
    q.amplitude = _calc_rate(q.high - q.low, q.pre_close) * YB

    return q


# ==================== 缓存 ====================

_cache: Optional[Dict[str, Quote]] = None
_cache_time: float = 0.0
_CACHE_TTL = 60  # 秒


def _get_cached() -> Dict[str, Quote]:
    """获取缓存，过期自动刷新"""
    global _cache, _cache_time
    now = time.time()
    if _cache is not None and (now - _cache_time) < _CACHE_TTL:
        return _cache

    quotes = _fetch_all()
    if quotes:
        _cache = quotes
        _cache_time = now
    return _cache or {}


def _fetch_all() -> Optional[Dict[str, Quote]]:
    """实际请求搜狐接口"""
    html = _http_get()
    if not html:
        return None

    quote_time = _extract_quote_time(html)

    prefix = "['indexlist',"
    prefix_len = len(prefix)
    if prefix not in html:
        return None

    try:
        start = html.index(prefix) + prefix_len
        end = html.index("']])") + 1
        data = html[start:end]

        result = {}
        arr = data.split("],")
        for item in arr:
            q = _parse_index_quote(item, quote_time)
            if q:
                result[q.symbol] = q
        return result if result else None
    except Exception:
        return None


# ==================== 公共接口 ====================


def get_index_realtime_sohu(symbol: str) -> Optional[Quote]:
    """
    获取单个指数实时行情。

    Args:
        symbol: 指数代码 "zs_000001"(上证), "zs_399001"(深证), "zs_399006"(创业板)

    Returns:
        Quote 或 None

    Examples:
        >>> q = get_index_realtime_sohu("zs_000001")
        >>> print(q.name, q.last_price, q.change_pct)
    """
    quotes = _get_cached()
    return quotes.get(symbol) or quotes.get(symbol.replace("zs_", ""))


def get_all_index_realtime_sohu() -> Dict[str, Quote]:
    """
    获取所有主要指数实时行情（带60秒缓存）。

    Returns:
        {指数代码: Quote} 字典，包含上证指数、深证成指、沪深300、创业板指等

    Examples:
        >>> quotes = get_all_index_realtime_sohu()
        >>> for code, q in quotes.items():
        ...     print(f"{q.name}: {q.last_price} ({q.change_pct:.2f}%)")
    """
    return _get_cached()
