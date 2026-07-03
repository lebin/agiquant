#!/usr/bin/env python3
"""
搜狐历史 K线数据 - 股票/基金日线

数据接口:
    https://q.stock.sohu.com/hisHq?code=cn_000001&start=20260501&end=20260702&period=d&stat=1

支持:
    市场: stock(股票), fund(基金)
    频率: 1d (仅日线)

特点:
    - 免费，无需注册
    - JSON格式返回，数据完整
    - 仅用 requests，零第三方SDK依赖
"""

from datetime import datetime
from typing import Optional

import pandas as pd
import requests

__all__ = ["get_sohu_kline"]

# ==================== 常量 ====================

SOHU_KLINE_URL = "https://q.stock.sohu.com/hisHq"
REQUEST_TIMEOUT = 10
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")


# ==================== 符号转换 ====================


def _symbol_to_sohu(symbol: str, market: str = "stock") -> Optional[str]:
    """
    转为搜狐格式: cn_000001

    Args:
        symbol: "000001", "000001.SZ", "600000.SH"
        market: stock / fund
    """
    code = symbol.strip()
    if "." in code:
        code, _ = code.split(".", 1)

    if not code.isdigit() or len(code) != 6:
        return None

    return f"cn_{code}"


# ==================== HTTP请求 ====================


def _http_get_sohu(
    sohu_symbol: str,
    start_date: str,
    end_date: str,
    period: str = "d",
) -> Optional[list]:
    """请求搜狐历史K线接口"""
    params = {
        "code": sohu_symbol,
        "start": start_date,
        "end": end_date,
        "period": period,
        "stat": "1",
    }
    try:
        resp = requests.get(
            SOHU_KLINE_URL,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and len(data) > 0:
                # data[0] = {"status": 0, "hq": [[...], [...], ...]}
                if isinstance(data[0], dict):
                    hq = data[0].get("hq", [])
                    if hq and isinstance(hq, list):
                        return hq
            # 部分响应格式: [[{...}]]
            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
                return data[0]
    except Exception:
        pass
    return None


# ==================== 公共接口 ====================


def get_sohu_kline(
    symbol: str,
    market: str = "stock",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """
    通过搜狐接口获取股票/基金历史日线数据。

    Args:
        symbol: 证券代码 "000001", "600000.SH", "159919" 等
        market: stock or fund
        start_date: 起始日期 "YYYYMMDD"，默认最近100个交易日
        end_date: 结束日期 "YYYYMMDD"，默认今天

    Returns:
        pd.DataFrame，datetime索引，列: open, high, low, close, volume, amount

    Examples:
        >>> df = get_sohu_kline("000001", market="stock")
        >>> df = get_sohu_kline("159919", market="fund", start_date="20250101")
    """
    if market not in ("stock", "fund"):
        return _empty_df()

    sohu_symbol = _symbol_to_sohu(symbol, market)
    if not sohu_symbol:
        return _empty_df()

    # 默认日期范围
    today = datetime.now().strftime("%Y%m%d")
    if not end_date:
        end_date = today
    if not start_date:
        start_date = (datetime.now() - pd.Timedelta(days=120)).strftime("%Y%m%d")

    raw = _http_get_sohu(sohu_symbol, start_date, end_date)
    if not raw:
        return _empty_df()

    try:
        # 搜狐格式: [[date, open, close, volume_change?, ..., high, low, volume, amount, ...], ...]
        # 实际索引: [0]日期 [1]开盘 [2]收盘 [4]换手率 [5]涨跌幅 [6]最高 [7]最低 [8]成交量(手) [9]成交额(万) [10]? [11]涨跌额
        records = []
        for row in raw:
            if len(row) < 10:
                continue
            try:
                records.append({
                    "datetime": row[0],
                    "open": float(row[1]),
                    "close": float(row[2]),
                    "high": float(row[6]),
                    "low": float(row[7]),
                    "volume": float(row[8]),
                    "amount": float(row[9]),
                    "turnover_rate": float(row[4]) if len(row) > 4 else 0,
                    "change_pct": float(row[5]) if len(row) > 5 else 0,
                })
            except (ValueError, TypeError, IndexError):
                continue

        if not records:
            return _empty_df()

        df = pd.DataFrame(records)
        df["datetime"] = pd.to_datetime(df["datetime"])
        df.set_index("datetime", inplace=True)
        df.index.name = "datetime"
        df = df.sort_index()
        return df

    except Exception:
        return _empty_df()


def _empty_df() -> pd.DataFrame:
    return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "amount"])
