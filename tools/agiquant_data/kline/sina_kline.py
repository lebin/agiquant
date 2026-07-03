#!/usr/bin/env python3
"""
新浪财经 K线数据 - 支持股票/指数/基金多周期K线

数据接口:
    https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData

支持:
    市场: stock(股票), index(指数), fund(基金)
    频率: 1d, 1w, 1M, 1h(60m), 30m, 15m, 5m, 1m

特点:
    - 免费，无需注册
    - 仅用 requests，零第三方SDK依赖
    - 支持多周期（包括分钟线）
"""

import json
from typing import Optional

import pandas as pd
import requests

__all__ = ["get_sina_kline", "SINA_FREQ_MAP", "symbol_to_sina"]

# ==================== 常量 ====================

SINA_KLINE_URL = (
    "https://money.finance.sina.com.cn/quotes_service/api/"
    "json_v2.php/CN_MarketData.getKLineData"
)
SINA_REFERER = "https://finance.sina.com.cn/"
REQUEST_TIMEOUT = 10

# 频率 → scale 参数映射
SINA_FREQ_MAP = {
    "1m": 1, "5m": 5, "15m": 15, "30m": 30,
    "1h": 60, "60m": 60,
    "1d": 240,
}

# 交易所前缀映射
_EXCHANGE_PREFIX = {"SH": "sh", "SZ": "sz", "BJ": "bj", "SSE": "sh", "SZSE": "sz", "BSE": "bj"}

# 支持的市场
SUPPORTED_MARKETS = ("stock", "index", "fund", "future")


# ==================== 符号转换 ====================

def symbol_to_sina(symbol: str, market: str = "stock") -> Optional[str]:
    """
    将证券代码转为新浪K线查询格式。

    Args:
        symbol: 证券代码，支持格式:
            - "000001" (纯数字，默认深交所)
            - "000001.SZ" / "600000.SH" (带交易所后缀)
            - "zs_000001" (指数代码)
        market: 市场类型 stock/index/fund

    Returns:
        新浪接口需要的符号，如 "sz000001", "sh600000", "sh000001"

    Examples:
        >>> symbol_to_sina("000001", "stock")
        'sz000001'
        >>> symbol_to_sina("600000.SH", "stock")
        'sh600000'
        >>> symbol_to_sina("000001", "index")
        'sh000001'
    """
    code = symbol.strip()

    # 带交易所后缀: "000001.SZ" → code="000001", ex="SZ"
    ex_code = None
    if "." in code:
        code, ex = code.split(".", 1)
        ex = ex.upper()
        if ex in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
            ex_code = ex
        else:
            # 非交易所后缀，保留原始
            code = symbol

    prefix = None

    if market in ("index", "idx"):
        # 指数规则
        pure_code = code.replace("zs_", "")
        if pure_code.startswith("39"):
            prefix = "sz"
        elif pure_code.startswith("89"):
            prefix = "bj"
        else:
            prefix = "sh"
        return f"{prefix}{pure_code}"

    if ex_code:
        prefix = _EXCHANGE_PREFIX.get(ex_code)
        if prefix:
            return f"{prefix}{code}"

    # 纯数字代码，按首位推断
    if code.startswith(("6", "5")):
        return f"sh{code}"
    elif code.startswith(("0", "3", "1", "2")):
        return f"sz{code}"
    elif code.startswith(("8", "4")):
        return f"bj{code}"

    return None


# ==================== HTTP请求 ====================

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")


def _http_get_kline(sina_symbol: str, scale: int, datalen: int = 10000) -> Optional[list]:
    """请求新浪K线接口"""
    url = f"{SINA_KLINE_URL}?symbol={sina_symbol}&scale={scale}&ma=no&datalen={datalen}"
    try:
        resp = requests.get(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Referer": SINA_REFERER,
            },
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 200:
            text = resp.text
            if not text or text.startswith("null") or text.startswith("None"):
                return None
            return json.loads(text)
    except requests.RequestException:
        pass
    except json.JSONDecodeError:
        pass
    return None


# ==================== 公共接口 ====================


def get_sina_kline(
    symbol: str,
    market: str = "stock",
    frequency: str = "1d",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    data_length: int = 10000,
) -> pd.DataFrame:
    """
    通过新浪接口获取K线数据。

    Args:
        symbol: 证券代码，支持 "000001", "600000.SH", "zs_000001" 等
        market: 市场类型 stock / index / fund
        frequency: K线周期 1d / 1w / 1M / 1h / 60m / 30m / 15m / 5m / 1m
        start_date: 起始日期 "YYYYMMDD"（仅1d/1w/1M有效）
        end_date: 结束日期 "YYYYMMDD"
        data_length: 获取K线根数上限，默认 10000

    Returns:
        pd.DataFrame，datetime索引，列: open, high, low, close, volume, amount

    Examples:
        >>> df = get_sina_kline("000001", market="stock", frequency="1d")
        >>> df = get_sina_kline("000001", market="index", frequency="1h")
        >>> df = get_sina_kline("jm2609", market="future", frequency="1d")  # 不支持，返回空
    """
    if market == "future":
        # 新浪K线不支持期货
        return _empty_df()

    scale = SINA_FREQ_MAP.get(frequency)
    if scale is None:
        raise ValueError(f"新浪K线不支持的频率: {frequency}，可选: {list(SINA_FREQ_MAP.keys())}")

    sina_symbol = symbol_to_sina(symbol, market)
    if not sina_symbol:
        return _empty_df()

    raw = _http_get_kline(sina_symbol, scale, data_length)
    if not raw:
        return _empty_df()

    try:
        df = pd.DataFrame(raw)
        df.rename(columns={"day": "datetime"}, inplace=True)
        df["datetime"] = pd.to_datetime(df["datetime"])
        df.set_index("datetime", inplace=True)
        df.index.name = "datetime"

        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce")

        # 补充 amount
        if "amount" not in df.columns and "volume" in df.columns and "close" in df.columns:
            df["amount"] = df["volume"] * df["close"]

        # 过滤无效数据
        if "volume" in df.columns:
            df = df[df["volume"] > 0]

        df = df.sort_index()

        # 日期过滤（仅日线及以上周期）
        if frequency in ("1d", "1w", "1M"):
            if start_date:
                df = df[df.index >= pd.Timestamp(start_date)]
            if end_date:
                df = df[df.index <= pd.Timestamp(end_date)]

        return df
    except Exception:
        return _empty_df()


def _empty_df() -> pd.DataFrame:
    """返回空DataFrame"""
    return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "amount"])
