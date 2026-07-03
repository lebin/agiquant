#!/usr/bin/env python3
"""
新浪财经 - 期货实时行情

数据接口:
    http://hq.sinajs.cn/list=nf_AU2404,nf_jm2609,...
    Referer: https://finance.sina.com.cn/

支持:
    市场: future(期货)
    交易所: 所有国内期货交易所 (SHFE/DCE/CZCE/CFFEX/INE/GFEX)

特点:
    - 免费，无需注册
    - 仅用 requests，零第三方SDK依赖
    - 支持批量查询
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Optional

import requests

from agiquant_data.models import Quote, _dec, _calc_rate, ZERO, YB

__all__ = ["get_future_realtime_sina", "get_future_realtime_batch"]

# ==================== 常量 ====================

SINA_QUOTE_URL = "http://hq.sinajs.cn/list="
SINA_REFERER = "https://finance.sina.com.cn/"
SINA_FUTURES_PREFIX = "nf_"
REQUEST_TIMEOUT = 6
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")

# 中金所品种代码（格式与非中金所不同）
_CFFEX_CODES = {"IF", "IC", "IH", "IM", "T", "TF", "TS", "TL"}


# ==================== HTTP请求 ====================


def _http_get(params: str) -> Optional[str]:
    """请求新浪行情接口"""
    try:
        resp = requests.get(
            SINA_QUOTE_URL + params,
            headers={
                "User-Agent": USER_AGENT,
                "Referer": SINA_REFERER,
            },
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.text
    except requests.RequestException:
        pass
    return None


# ==================== 符号处理 ====================


def _clean_code(symbol: str) -> str:
    """去除交易所后缀，返回纯合约代码大写"""
    if "." in symbol:
        symbol = symbol.split(".")[0]
    return symbol.upper().strip()


def _is_cffex(code: str) -> bool:
    """判断是否中金所品种"""
    prefix = "".join(c for c in code if c.isalpha()).upper()
    return prefix in _CFFEX_CODES


# ==================== 解析 ====================


def _parse_datetime(date_s: str, time_s: str) -> datetime:
    """解析新浪日期时间"""
    try:
        combined = date_s.strip().replace('"', "") + time_s.strip().replace('"', "")
        pure = "".join(ch for ch in combined if ch.isdigit())
        if len(pure) >= 14:
            return datetime.strptime(pure[:14], "%Y%m%d%H%M%S")
        elif len(pure) >= 8:
            return datetime.strptime(pure[:8], "%Y%m%d")
    except Exception:
        pass
    return datetime.now()


def _parse_future_quote(code: str, data: str) -> Optional[Quote]:
    """
    解析新浪期货行情数据

    非中金所格式 (~表示分隔):
        [0]名称 [1]时间 [2]开盘 [3]最高 [4]最低 [5]昨收 [6]买价 [7]卖价
        [8]最新价 [9]结算价 [10]昨结算 [11]买量 [12]卖量 [13]持仓 [14]成交量
        [15]交易所 [16]品种名 [17]日期 [27]均价

    中金所格式:
        [0]开盘 [1]最高 [2]最低 [3]最新价 [4]成交量 [5]成交额 [6]持仓量
        [7]最新价 [8]结算价 [9]昨结算 [13]昨结算 [14]前均 [36]日期 [37]时间
        [48]均价
    """
    try:
        data = data.strip().strip('"')
        d = data.split(",")

        cffex = _is_cffex(code)

        if cffex:
            dt_idx, ti_idx = 36, 37
            p_idx, o_idx, h_idx, l_idx, c_idx = 3, 0, 1, 2, 3
            a_idx, pa_idx, pc_idx = 48, 14, 13
            hv_idx, tv_idx = 6, 4
            bid_idx, ask_idx = None, None
            bv_idx, sv_idx = None, None
        else:
            dt_idx, ti_idx = 17, 1
            p_idx, o_idx, h_idx, l_idx, c_idx = 8, 2, 3, 4, 8
            a_idx, pa_idx, pc_idx = 27, 10, 10
            hv_idx, tv_idx = 13, 14
            bid_idx, ask_idx = 6, 7
            bv_idx, sv_idx = 11, 12

        max_idx = max(dt_idx, ti_idx, p_idx, o_idx, h_idx, l_idx, c_idx,
                      a_idx, pa_idx, pc_idx, hv_idx, tv_idx)
        if bid_idx is not None:
            max_idx = max(max_idx, bid_idx, ask_idx, bv_idx, sv_idx)

        if len(d) <= max_idx:
            return None

        q = Quote()
        q.timestamp = _parse_datetime(d[dt_idx], d[ti_idx])
        q.symbol = code
        q.name = d[0].strip() if not cffex else code
        q.market = "future"
        q.exchange = "CFFEX" if cffex else d[15].strip() if len(d) > 15 else ""

        # 价格
        q.open = _dec(d[o_idx])
        q.high = _dec(d[h_idx])
        q.low = _dec(d[l_idx])
        q.close = _dec(d[c_idx])
        q.last_price = _dec(d[p_idx])
        q.pre_close = _dec(d[pc_idx])

        # 量能
        q.volume = _dec(d[tv_idx], 0)
        q.open_interest = _dec(d[hv_idx], 0)
        q.amount = _dec(0)  # 新浪期货接口不直接提供成交额

        # 均价/结算
        avg_val = _dec(d[a_idx])
        pre_avg_val = _dec(d[pa_idx])
        close_val = q.close

        # 涨跌
        q.change_pct = _calc_rate(close_val - q.pre_close, q.pre_close) * YB
        q.amplitude = _calc_rate(q.high - q.low, q.pre_close) * YB

        # 盘口
        if bid_idx is not None:
            q.bid_price = _dec(d[bid_idx])
            q.ask_price = _dec(d[ask_idx])
            q.bid_volume = _dec(d[bv_idx], 0)
            q.ask_volume = _dec(d[sv_idx], 0)

        return q
    except Exception:
        return None


# ==================== 公共接口 ====================


def get_future_realtime_sina(symbol: str) -> Optional[Quote]:
    """
    获取单个期货合约的实时行情。

    Args:
        symbol: 合约代码 "jm2609", "AU2404", "rb2605.SHFE", "jm2609.DCE"

    Returns:
        Quote 对象，或 None

    Examples:
        >>> q = get_future_realtime_sina("jm2609")
        >>> print(q.last_price, q.volume, q.open_interest)
    """
    result = get_future_realtime_batch([symbol])
    return result.get(_clean_code(symbol)) if result else None


def get_future_realtime_batch(symbols: List[str]) -> Dict[str, Quote]:
    """
    批量获取期货实时行情。

    Args:
        symbols: 合约代码列表 ["jm2609", "rb2605", "AU2404"]

    Returns:
        {纯合约代码: Quote} 字典

    Examples:
        >>> quotes = get_future_realtime_batch(["jm2609", "rb2605", "au2404.shfe"])
        >>> for code, q in quotes.items():
        ...     print(code, q.last_price)
    """
    if not symbols:
        return {}

    # 构建映射: 大写的纯代码 → 原始代码
    code_map = {}  # UPPER_PURE → original
    pure_codes = []
    for s in symbols:
        pure = _clean_code(s)
        code_map[pure] = s
        pure_codes.append(pure)

    params = ",".join(f"{SINA_FUTURES_PREFIX}{c}" for c in pure_codes)
    js = _http_get(params)
    if not js:
        return {}

    result = {}
    try:
        cleaned = re.sub(r'\s+', '', js)
        lines = cleaned.split(";")

        for i, code in enumerate(pure_codes):
            if i >= len(lines):
                break
            line = lines[i]
            if not line:
                continue
            start = line.find('"')
            end = line.rfind('"')
            if start == -1 or end == -1 or start == end:
                continue
            data = line[start:end + 1]

            q = _parse_future_quote(code, data)
            if q:
                # 恢复原始代码
                orig = code_map.get(code, code)
                q.symbol = orig
                result[orig] = q
    except Exception:
        pass

    return result
