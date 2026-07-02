#!/usr/bin/env python3
"""
交易所官网 K线数据 - 期货日线

数据接口:
    DCE(大商所):   POST JSON → http://www.dce.com.cn/dcereport/publicweb/dailystat/dayQuotes
    CZCE(郑商所):  GET TXT   → https://www.czce.com.cn/cn/DFSStaticFiles/Future/{year}/{date}/FutureDataDaily.txt
    SHFE(上期所):  GET JSON  → https://www.shfe.com.cn/data/tradedata/future/dailydata/kx_{date}.dat
    INE(能源中心): GET JSON  → https://www.ine.cn/data/tradedata/future/dailydata/kx_{date}.dat
    CFFEX(中金所): GET CSV   → http://www.cffex.com.cn/sj/hqsj/rtj/{yearMonth}/{dd}/{date}_1.csv
    GFEX(广期所):  POST FORM → http://www.gfex.com.cn/u/interfacesWebTiDayQuotes/loadList

支持:
    市场: future(期货)
    频率: 1d (仅日线)

特点:
    - 直接从各交易所官网获取原始数据
    - 免费，无需注册
    - 仅用 requests，零第三方SDK依赖
"""

import json
from datetime import datetime
from typing import Optional, Dict, List

import pandas as pd
import requests

__all__ = ["get_exchange_kline", "EXCHANGE_APIS", "SUPPORTED_EXCHANGES"]

# ==================== 常量 ====================

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/108.0.5359.215 Safari/537.36"
)

REQUEST_TIMEOUT = 15

SUPPORTED_EXCHANGES = ("dce", "czce", "shfe", "ine", "cffex", "gfex")

# 交易所API配置
EXCHANGE_APIS = {
    "dce": {
        "url": "http://www.dce.com.cn/dcereport/publicweb/dailystat/dayQuotes",
        "method": "POST",
        "content_type": "application/json",
        "body": {
            "varietyId": "all",
            "tradeDate": "{date}",
            "tradeType": "1",
            "contractId": "",
            "lang": "zh",
            "optionSeries": "",
            "statisticsType": 0,
        },
        "encoding": "utf-8",
    },
    "czce": {
        "url": "https://www.czce.com.cn/cn/DFSStaticFiles/Future/{year}/{date}/FutureDataDaily.txt",
        "method": "GET",
        "encoding": "utf-8",
    },
    "shfe": {
        "url": "https://www.shfe.com.cn/data/tradedata/future/dailydata/kx_{date}.dat",
        "method": "GET",
        "encoding": "utf-8",
    },
    "ine": {
        "url": "https://www.ine.cn/data/tradedata/future/dailydata/kx_{date}.dat",
        "method": "GET",
        "encoding": "utf-8",
    },
    "cffex": {
        "url": "http://www.cffex.com.cn/sj/hqsj/rtj/{yearMonth}/{dd}/{date}_1.csv",
        "method": "GET",
        "encoding": "gbk",
    },
    "gfex": {
        "url": "http://www.gfex.com.cn/u/interfacesWebTiDayQuotes/loadList",
        "method": "POST",
        "content_type": "application/x-www-form-urlencoded",
        "body": {"trade_date": "{date}", "trade_type": "0"},
        "encoding": "utf-8",
    },
}


# ==================== HTTP请求 ====================


def _http_get(url: str, encoding: str = "utf-8") -> Optional[str]:
    """GET请求"""
    try:
        resp = requests.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT
        )
        if resp.status_code == 200:
            resp.encoding = encoding
            return resp.text
    except requests.RequestException:
        pass
    return None


def _http_post_json(url: str, body: dict) -> Optional[dict]:
    """POST JSON请求"""
    try:
        resp = requests.post(
            url,
            json=body,
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": "application/json",
                "clientId": "web",
            },
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


def _http_post_form(url: str, data: dict) -> Optional[dict]:
    """POST Form请求"""
    try:
        resp = requests.post(
            url,
            data=data,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


# ==================== 各交易所下载器 ====================


def _download_dce(date_str: str) -> Optional[pd.DataFrame]:
    """大商所 DCE"""
    api = EXCHANGE_APIS["dce"]
    body = {k: (date_str if v == "{date}" else v) for k, v in api["body"].items()}
    result = _http_post_json(api["url"], body)

    if not result or result.get("success") is not True:
        return None

    rows = result.get("data", [])
    if not rows or len(rows) <= 3:
        return None

    records = []
    for row in rows:
        variety = (row.get("variety") or "").replace(" ", "")
        if "计" in variety or "均价" in variety:
            continue
        try:
            records.append({
                "symbol": (row.get("variety") or "").replace(" ", "")
                + "_"
                + row.get("contractId", ""),
                "date": date_str,
                "open": float(row.get("open", 0) or 0),
                "high": float(row.get("high", 0) or 0),
                "low": float(row.get("low", 0) or 0),
                "close": float(row.get("close", 0) or 0),
                "volume": float(row.get("volumn", 0) or 0),
                "amount": float(row.get("turnover", 0) or 0),
                "open_interest": float(row.get("openInterest", 0) or 0),
                "pre_settle": float(row.get("lastClear", 0) or 0),
                "settle": float(row.get("clearPrice", 0) or 0),
            })
        except (ValueError, TypeError):
            continue

    return pd.DataFrame(records) if records else None


def _download_czce(date_str: str) -> Optional[pd.DataFrame]:
    """郑商所 CZCE"""
    dt = datetime.strptime(date_str, "%Y%m%d")
    api = EXCHANGE_APIS["czce"]
    url = api["url"].format(year=dt.year, date=date_str)

    content = _http_get(url, api["encoding"])
    if not content or len(content.strip()) < 50:
        return None

    lines = content.strip().split("\n")
    if len(lines) < 2:
        return None

    records = []
    for line in lines[1:]:
        parts = line.replace(",", "").split("|")
        if len(parts) < 12:
            continue
        # 格式: 品种|合约|前结算|开盘|最高|最低|收盘|结算|涨跌|涨跌1|成交量|持仓量|持仓变化|成交额
        try:
            records.append({
                "symbol": f"{parts[0].strip()}_{parts[1].strip()}",
                "date": date_str,
                "open": float(parts[4] or 0),
                "high": float(parts[5] or 0),
                "low": float(parts[6] or 0),
                "close": float(parts[7] or 0),
                "volume": float(parts[10] or 0),
                "amount": float(parts[13] or 0),
                "open_interest": float(parts[11] or 0),
                "pre_settle": float(parts[3] or 0),
                "settle": float(parts[8] or 0),
            })
        except (ValueError, TypeError, IndexError):
            continue

    return pd.DataFrame(records) if records else None


def _download_shfe_or_ine(exchange: str, date_str: str) -> Optional[pd.DataFrame]:
    """上期所 SHFE / 能源中心 INE"""
    api = EXCHANGE_APIS[exchange]
    url = api["url"].format(date=date_str)

    content = _http_get(url, api["encoding"])
    if not content or len(content.strip()) < 50:
        return None

    try:
        data = json.loads(content)
        rows = data.get("o_curinstrument", []) if exchange == "shfe" else data.get("data", [])
        if isinstance(rows, dict):
            rows = list(rows.values())
        if not rows:
            return None

        records = []
        for row in rows:
            # SHFE/INE JSON格式: PRODUCTID, DELIVERYMONTH, OPENPRICE, HIGHESTPRICE, ...
            try:
                if isinstance(row, dict):
                    records.append({
                        "symbol": f"{row.get('PRODUCTID', '').strip()}_{row.get('DELIVERYMONTH', '').strip()}",
                        "date": date_str,
                        "open": float(row.get("OPENPRICE", 0) or 0),
                        "high": float(row.get("HIGHESTPRICE", 0) or 0),
                        "low": float(row.get("LOWESTPRICE", 0) or 0),
                        "close": float(row.get("CLOSEPRICE", 0) or 0),
                        "volume": float(row.get("VOLUME", 0) or 0),
                        "amount": float(row.get("TURNOVER", 0) or 0),
                        "open_interest": float(row.get("OPENINTEREST", 0) or 0),
                        "pre_settle": float(row.get("PRESETTLEMENTPRICE", 0) or 0),
                        "settle": float(row.get("SETTLEMENTPRICE", 0) or 0),
                    })
                elif isinstance(row, list):
                    records.append({
                        "symbol": f"{row[0]}_{row[1]}" if len(row) > 1 else "",
                        "date": date_str,
                        "open": float(row[2] or 0) if len(row) > 2 else 0,
                        "high": float(row[3] or 0) if len(row) > 3 else 0,
                        "low": float(row[4] or 0) if len(row) > 4 else 0,
                        "close": float(row[5] or 0) if len(row) > 5 else 0,
                        "volume": float(row[7] or 0) if len(row) > 7 else 0,
                        "amount": float(row[8] or 0) if len(row) > 8 else 0,
                        "open_interest": float(row[9] or 0) if len(row) > 9 else 0,
                        "pre_settle": float(row[6] or 0) if len(row) > 6 else 0,
                        "settle": float(row[10] or 0) if len(row) > 10 else 0,
                    })
            except (ValueError, TypeError):
                continue

        return pd.DataFrame(records) if records else None
    except (json.JSONDecodeError, Exception):
        return None


def _download_cffex(date_str: str) -> Optional[pd.DataFrame]:
    """中金所 CFFEX"""
    api = EXCHANGE_APIS["cffex"]
    year_month = date_str[:6]
    dd = date_str[6:8]
    url = api["url"].format(yearMonth=year_month, dd=dd, date=date_str)

    content = _http_get(url, api["encoding"])
    if not content or len(content.strip()) < 50:
        return None

    lines = content.strip().split("\n")
    if len(lines) < 2:
        return None

    records = []
    for line in lines[1:]:
        parts = line.replace('"', "").split(",")
        if len(parts) < 10:
            continue
        try:
            records.append({
                "symbol": f"{parts[0].strip()}_{parts[1].strip()}",
                "date": date_str,
                "open": float(parts[2] or 0),
                "high": float(parts[3] or 0),
                "low": float(parts[4] or 0),
                "close": float(parts[5] or 0),
                "volume": float(parts[7] or 0),
                "amount": float(parts[8] or 0),
                "open_interest": float(parts[9] or 0) if len(parts) > 9 else 0,
                "pre_settle": float(parts[6] or 0),
                "settle": float(parts[10] or 0) if len(parts) > 10 else 0,
            })
        except (ValueError, TypeError):
            continue

    return pd.DataFrame(records) if records else None


def _download_gfex(date_str: str) -> Optional[pd.DataFrame]:
    """广期所 GFEX"""
    api = EXCHANGE_APIS["gfex"]
    data = {k: (date_str if v == "{date}" else v) for k, v in api["body"].items()}
    result = _http_post_form(api["url"], data)

    if not result:
        return None

    rows = result.get("data", [])
    if not rows:
        return None

    records = []
    for row in rows:
        if isinstance(row, dict):
            variety = row.get("variety", "").strip()
            contract = row.get("contractCode", "").strip()
            if not variety or not contract:
                continue
            try:
                records.append({
                    "symbol": f"{variety}_{contract}",
                    "date": date_str,
                    "open": float(row.get("openPrice", 0) or 0),
                    "high": float(row.get("highPrice", 0) or 0),
                    "low": float(row.get("lowPrice", 0) or 0),
                    "close": float(row.get("closePrice", 0) or 0),
                    "volume": float(row.get("matchVol", 0) or 0),
                    "amount": float(row.get("turnover", 0) or 0),
                    "open_interest": float(row.get("openInterest", 0) or 0),
                    "pre_settle": float(row.get("clearPrice", 0) or 0),
                    "settle": float(row.get("settlePrice", 0) or 0),
                })
            except (ValueError, TypeError):
                continue

    return pd.DataFrame(records) if records else None


# 交易所下载器映射
_EXCHANGE_DOWNLOADERS = {
    "dce": _download_dce,
    "czce": _download_czce,
    "shfe": lambda d: _download_shfe_or_ine("shfe", d),
    "ine": lambda d: _download_shfe_or_ine("ine", d),
    "cffex": _download_cffex,
    "gfex": _download_gfex,
}


# ==================== 公共接口 ====================


def get_exchange_kline(
    exchange: str,
    date_str: Optional[str] = None,
    symbol: Optional[str] = None,
) -> pd.DataFrame:
    """
    从交易所官网获取期货日线数据。

    Args:
        exchange: 交易所代码 dce/czce/shfe/ine/cffex/gfex
        date_str: 日期 "YYYYMMDD"，默认昨天
        symbol: 可选，过滤指定合约（如 "jm2609"）

    Returns:
        pd.DataFrame，列: symbol, date, open, high, low, close, volume, amount,
                            open_interest, pre_settle, settle

    Examples:
        >>> df = get_exchange_kline("dce", "20260701")
        >>> df = get_exchange_kline("shfe", symbol="rb2605")
    """
    exchange = exchange.lower()
    if exchange not in _EXCHANGE_DOWNLOADERS:
        raise ValueError(
            f"不支持的交易所: {exchange}，可选: {', '.join(SUPPORTED_EXCHANGES)}"
        )

    if date_str is None:
        date_str = (datetime.now() - pd.Timedelta(days=1)).strftime("%Y%m%d")

    downloader = _EXCHANGE_DOWNLOADERS[exchange]
    df = downloader(date_str)

    if df is None or df.empty:
        return _empty_df()

    # 日期标准化
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])

    # 合约过滤
    if symbol:
        df = df[df["symbol"].str.contains(symbol, case=False, na=False)]

    return df


def _empty_df() -> pd.DataFrame:
    return pd.DataFrame()
