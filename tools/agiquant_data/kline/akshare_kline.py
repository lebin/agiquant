#!/usr/bin/env python3
"""
AKShare K线数据 - 支持全市场多周期K线

依赖:
    pip install akshare>=1.18.64

支持:
    市场: stock(股票), future(期货), index(指数), fund(基金)
    频率: 1d, 1w, 1M (全市场) + 股票分钟线

特点:
    - 免费开源
    - 覆盖全品种
    - 多数据源自动降级（东方财富 → 新浪 → 各专有接口）
"""

from datetime import datetime
from typing import Optional

import pandas as pd

__all__ = ["get_akshare_kline", "AK_FREQ_MAP", "SUPPORTED_MARKETS"]

# ==================== 安全导入 ====================

try:
    import akshare as ak

    _AK_AVAILABLE = True
except ImportError:
    ak = None
    _AK_AVAILABLE = False

# ==================== 常量 ====================

STOCK_EXCHANGES = {"SH", "SZ", "BJ", "SSE", "SZSE", "BSE"}
FUTURE_EXCHANGES = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}

# AKShare 支持的频率
AK_FREQ_MAP = {"1d": "daily", "1w": "weekly", "1M": "monthly"}

# 支持的市场
SUPPORTED_MARKETS = ("stock", "future", "index", "fund")


# ==================== 符号解析 ====================


def _parse_symbol(symbol: str, market: str) -> tuple:
    """
    解析品种代码为 (code, exchange_raw)。

    Examples:
        "000001.SZ" → ("000001", "SZ")
        "jm2609.DCE" → ("jm2609", "DCE")
        "000001" → ("000001", None)
        "rb2605" → ("rb2605", None)  # 期货无后缀，需按品种推断
    """
    if "." in symbol:
        code, exchange = symbol.split(".", 1)
        return code.strip(), exchange.strip().upper()
    return symbol.strip(), None


def _infer_exchange(code: str, market: str) -> str:
    """推断交易所"""
    code = code.upper().replace("ZS_", "")

    if market == "future":
        # 按期货品种代码推断交易所
        shfe_codes = {"CU", "AL", "ZN", "PB", "NI", "SN", "AU", "AG", "RB",
                      "WR", "HC", "SS", "BU", "RU", "FU", "SP", "NR", "BC", "LU"}
        dce_codes = {"C", "CS", "A", "B", "M", "Y", "P", "L", "V", "PP",
                     "J", "JM", "I", "JD", "EG", "EB", "PG", "LH", "RR", "FB", "BB"}
        czce_codes = {"CF", "SR", "TA", "MA", "FG", "RM", "OI", "RS", "RI",
                      "JR", "LR", "WH", "PM", "SF", "SM", "UR", "SA", "PF", "CY", "CJ", "AP"}
        cffex_codes = {"IF", "IC", "IH", "IM", "T", "TF", "TS", "TL"}
        gfex_codes = {"SI", "LC"}

        prefix = "".join(c for c in code if c.isalpha()).upper()
        if prefix in shfe_codes:
            return "SHFE"
        elif prefix in dce_codes:
            return "DCE"
        elif prefix in czce_codes:
            return "CZCE"
        elif prefix in cffex_codes:
            return "CFFEX"
        elif prefix in gfex_codes:
            return "GFEX"
        return "DCE"  # 默认

    elif market == "index":
        return "INDEX"

    elif market in ("stock", "fund"):
        if code.startswith(("6", "5")):
            return "SH"
        elif code.startswith(("0", "3", "1", "2")):
            return "SZ"
        elif code.startswith(("8", "4")):
            return "BJ"
        return "SH"

    return "SH"


# ==================== K线获取 ====================


def get_akshare_kline(
    symbol: str,
    market: str = "stock",
    frequency: str = "1d",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """
    通过 AKShare 获取K线数据。

    Args:
        symbol: 证券代码，支持:
            - 股票: "000001", "600000.SH", "000001.SZ"
            - 期货: "jm2609", "rb2605.SHFE", "jm2609.DCE"
            - 指数: "000001" (上证指数)
            - 基金: "159919" (ETF)
        market: 市场类型 stock / future / index / fund
        frequency: K线周期 1d / 1w / 1M
        start_date: 起始日期 "YYYYMMDD"
        end_date: 结束日期 "YYYYMMDD"

    Returns:
        pd.DataFrame，datetime索引，标准OHLCV列

    Examples:
        >>> df = get_akshare_kline("000001", market="stock", frequency="1d")
        >>> df = get_akshare_kline("jm2609", market="future", frequency="1d")
        >>> df = get_akshare_kline("000001", market="index", frequency="1M")
    """
    if not _AK_AVAILABLE:
        raise ImportError("akshare 未安装，请执行: pip install akshare")

    code, exchange_in = _parse_symbol(symbol, market)
    exchange = exchange_in if exchange_in else _infer_exchange(code, market)

    if market in ("stock", "fund"):
        return _fetch_stock_kline(code, exchange, frequency, start_date, end_date)
    elif market == "future":
        return _fetch_future_kline(code, exchange, frequency, start_date, end_date)
    elif market == "index":
        return _fetch_index_kline(code, start_date, end_date)
    else:
        return _empty_df()


def _fetch_stock_kline(
    code: str, exchange: str, frequency: str,
    start_date: Optional[str], end_date: Optional[str]
) -> pd.DataFrame:
    """股票/基金 K线 - 多源降级"""
    prefix = {"SH": "sh", "SZ": "sz", "BJ": "bj"}.get(exchange, "sh")
    full_code = f"{prefix}{code}"

    period = AK_FREQ_MAP.get(frequency, "daily")

    if frequency in ("1d", "1w", "1M"):
        # 优先: 东方财富 stock_zh_a_hist
        try:
            df = ak.stock_zh_a_hist(
                symbol=code, period=period,
                start_date=start_date, end_date=end_date,
            )
            if not df.empty:
                return _normalize_df(df)
        except Exception:
            pass

        # 回退1: 新浪 stock_zh_a_daily
        try:
            df = ak.stock_zh_a_daily(symbol=full_code, adjust="")
            if not df.empty:
                if "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"])
                    if start_date:
                        df = df[df["date"] >= pd.Timestamp(start_date)]
                    if end_date:
                        df = df[df["date"] <= pd.Timestamp(end_date)]
                return _normalize_df(df)
        except Exception:
            pass

        # 回退2: ETF专用 fund_etf_hist_sina
        if exchange in ("SH", "SZ"):
            try:
                df = ak.fund_etf_hist_sina(symbol=full_code)
                if not df.empty:
                    if "date" in df.columns:
                        df["date"] = pd.to_datetime(df["date"])
                        if start_date:
                            df = df[df["date"] >= pd.Timestamp(start_date)]
                        if end_date:
                            df = df[df["date"] <= pd.Timestamp(end_date)]
                    return _normalize_df(df)
            except Exception:
                pass
    else:
        # 分钟线
        try:
            df = ak.stock_zh_a_minute(symbol=f"{code}.{exchange}", period=frequency)
            return _normalize_df(df)
        except Exception:
            pass

    return _empty_df()


def _fetch_future_kline(
    code: str, exchange: str, frequency: str,
    start_date: Optional[str], end_date: Optional[str]
) -> pd.DataFrame:
    """期货 K线 - 多源降级"""
    # 优先: futures_zh_daily_sina
    try:
        symbol_code = f"{code}{exchange.lower()}" if not code.lower().endswith(
            exchange.lower()) else code.lower()
        df = ak.futures_zh_daily_sina(symbol=symbol_code)
        if not df.empty:
            return _normalize_df(df)
    except Exception:
        pass

    # 回退1: futures_main_sina
    try:
        df = ak.futures_main_sina(symbol=code)
        if not df.empty:
            return _normalize_df(df)
    except Exception:
        pass

    # 回退2: futures_hist_em
    try:
        df = ak.futures_hist_em(symbol=code)
        if not df.empty:
            return _normalize_df(df)
    except Exception:
        pass

    return _empty_df()


def _fetch_index_kline(
    code: str, start_date: Optional[str], end_date: Optional[str]
) -> pd.DataFrame:
    """指数 K线"""
    try:
        df = ak.index_zh_a_hist(
            symbol=code, period="daily",
            start_date=start_date, end_date=end_date,
        )
        if not df.empty:
            return _normalize_df(df)
    except Exception:
        pass

    # 回退: stock_zh_index_daily
    try:
        prefix = "sh" if code.startswith(("000", "60")) else "sz"
        df = ak.stock_zh_index_daily(symbol=f"{prefix}{code}")
        if not df.empty:
            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"])
                if start_date:
                    df = df[df["date"] >= pd.Timestamp(start_date)]
                if end_date:
                    df = df[df["date"] <= pd.Timestamp(end_date)]
            return _normalize_df(df)
    except Exception:
        pass

    return _empty_df()


# ==================== 标准化 ====================


def _normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    """标准化 DataFrame 列名和格式"""
    if df.empty:
        return df

    column_mapping = {
        "日期": "datetime", "时间": "datetime", "交易日期": "datetime", "date": "datetime",
        "open": "open", "开盘": "open", "开盘价": "open", "今开盘": "open",
        "high": "high", "最高": "high", "最高价": "high",
        "low": "low", "最低": "low", "最低价": "low",
        "close": "close", "收盘": "close", "收盘价": "close", "最新价": "close",
        "volume": "volume", "成交量": "volume", "vol": "volume",
        "amount": "amount", "成交额": "amount",
        "持仓量": "open_interest",
    }

    df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})

    if "datetime" in df.columns:
        df["datetime"] = pd.to_datetime(df["datetime"])
        df.set_index("datetime", inplace=True)

    return df


def _empty_df() -> pd.DataFrame:
    """返回空DataFrame"""
    return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "amount"])
