#!/usr/bin/env python3
"""
腾讯证券 - 股票/基金实时行情

数据接口:
    https://web.sqt.gtimg.cn/utf8/q=sh600011,sz000001?r=0.3757

支持:
    市场: stock(股票), fund(基金)
    交易所: SH(上交所), SZ(深交所), BJ(北交所)

特点:
    - 免费，无需注册
    - 仅用 requests，零第三方SDK依赖
    - 支持批量查询
    - 数据完整（包含盘口/流通股本/换手率等）
"""

import random
import re
from datetime import datetime
from typing import Dict, List, Optional

import requests

from agiquant_data.models import Quote, _dec, _calc_rate, ZERO, YB

__all__ = ["get_stock_realtime_tencent", "get_stock_realtime_batch"]

# ==================== 常量 ====================

TENCENT_QUOTE_URL = "https://web.sqt.gtimg.cn/utf8/q=CODELIST?r=RANDOM"
REQUEST_TIMEOUT = 5

# ~ 分隔字段索引（股票 & 基金共用）
IDX_NAME = 1
IDX_CODE = 2
IDX_PRICE = 3
IDX_PRE_CLOSE = 4
IDX_OPEN = 5
IDX_DATE = 30
IDX_HIGHEST = 33
IDX_LOWEST = 34
IDX_TURNOVER_VOLUME = 36  # 成交量（手）
IDX_TURNOVER_RATE = 38  # 换手率（%*100）
IDX_TURNOVER_AMOUNT = 57  # 成交金额（元）
IDX_HOLDING_VOLUME = 72  # 流通股本（股）

# 前缀映射
PREFIX_MAP = {"SH": "sh", "SZ": "sz", "BJ": "bj"}

# ETF/LOF 前缀判断
ETF_PREFIXES = ("159", "510", "511", "512", "513", "514", "515", "516", "517", "518", "588")
LOF_PREFIXES = tuple(
    str(i)
    for i in list(range(160, 170))
    + [501, 502, 506]
)


# ==================== HTTP请求 ====================

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")


def _http_get(code_list: str) -> Optional[str]:
    """请求腾讯行情接口（带重试: 2s → 5s）"""
    url = TENCENT_QUOTE_URL.replace("CODELIST", code_list).replace(
        "RANDOM", str(random.random())
    )

    for timeout in (2, 5):
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
            )
            if resp.status_code == 200:
                return resp.text
        except requests.RequestException:
            continue
    return None


# ==================== 符号处理 ====================


def _symbol_to_tencent(symbol: str) -> Optional[str]:
    """
    将证券代码转为腾讯查询格式 "sh600011"

    支持输入格式:
        - "sh600011" (已有前缀)
        - "000001.SZ" / "600000.SH" / "000415.SZSE"
        - "000001" / "600000" (纯数字推测)
        - "159949" (ETF)
    """
    sym = symbol.strip()

    # 已有小写前缀
    if re.match(r'^[a-z]{2}\d', sym, re.IGNORECASE):
        return sym.lower()

    # 带交易所后缀
    if "." in sym:
        code, ex = sym.split(".", 1)
        ex = ex.upper()
        ex_map = {"SZSE": "SZ", "SSE": "SH", "BSE": "BJ"}
        ex_short = ex_map.get(ex, ex)
        prefix = PREFIX_MAP.get(ex_short, "")
        if prefix and code:
            return f"{prefix}{code}"
        sym = code

    # 纯代码推测
    if sym.startswith(("6", "5")):
        return f"sh{sym}"
    elif sym.startswith(("0", "3", "1", "2")):
        return f"sz{sym}"
    elif sym.startswith(("8", "4")):
        return f"bj{sym}"

    return None


def _is_fund(code: str) -> bool:
    """判断是否为基金"""
    return code.startswith(ETF_PREFIXES) or code.startswith(LOF_PREFIXES)


# ==================== 解析 ====================


def _parse_date(date_str: str) -> Optional[datetime]:
    """解析腾讯日期格式: 20260525161427"""
    try:
        return datetime.strptime(date_str.strip()[:14], "%Y%m%d%H%M%S")
    except Exception:
        return None


def _parse_quote(line: str) -> Optional[Quote]:
    """
    解析腾讯行情数据行

    格式: v_sh600011="1~华能国际~600011~8.63~8.73~8.68~..."
    """
    try:
        start = line.find('"')
        end = line.rfind('"')
        if start == -1 or end == -1 or start == end:
            return None
        data = line[start + 1:end]
        d = data.split("~")

        if len(d) <= IDX_HOLDING_VOLUME:
            return None

        code = d[IDX_CODE].strip()
        is_688 = code.startswith("688")

        q = Quote()
        q.timestamp = _parse_date(d[IDX_DATE]) or datetime.now()
        q.symbol = code
        q.name = d[IDX_NAME].strip()
        q.market = "fund" if _is_fund(code) else "stock"
        q.exchange = "SH" if code.startswith(("6", "5")) else ("SZ" if code.startswith(("0", "3", "1", "2")) else "BJ")

        # 价格
        q.last_price = _dec(d[IDX_PRICE])
        q.open = _dec(d[IDX_OPEN])
        q.high = _dec(d[IDX_HIGHEST])
        q.low = _dec(d[IDX_LOWEST])
        q.close = _dec(d[IDX_PRICE])
        q.pre_close = _dec(d[IDX_PRE_CLOSE])

        # 流通股本: 股 → 手 (/100)
        q.float_shares = (_dec(d[IDX_HOLDING_VOLUME]) / YB).quantize(
            _dec(1).quantize(1), 4
        )

        # 成交量
        if is_688:
            q.volume = (_dec(d[IDX_TURNOVER_VOLUME]) / YB).quantize(_dec(1).quantize(1), 0)
        else:
            q.volume = _dec(d[IDX_TURNOVER_VOLUME], 0)

        # 成交金额: 元 → 万元
        q.amount = (_dec(d[IDX_TURNOVER_AMOUNT]) / _dec(10000)).quantize(
            _dec(1).quantize(1), 0
        )

        # 换手率: %*100 → %
        q.turnover_rate = _dec(d[IDX_TURNOVER_RATE]) / YB

        # 涨跌幅
        q.change_pct = _calc_rate(q.last_price - q.pre_close, q.pre_close) * YB

        # 振幅
        q.amplitude = _calc_rate(q.high - q.low, q.pre_close) * YB

        return q
    except Exception:
        return None


# ==================== 公共接口 ====================


def get_stock_realtime_tencent(symbol: str) -> Optional[Quote]:
    """
    获取单个股票/基金实时行情。

    Args:
        symbol: "000001.SZ", "600000.SH", "159919" 等

    Returns:
        Quote 或 None

    Examples:
        >>> q = get_stock_realtime_tencent("000001.SZ")
        >>> print(q.last_price, q.change_pct)
    """
    result = get_stock_realtime_batch([symbol])
    return result.get(symbol.strip()) if result else None


def get_stock_realtime_batch(symbols: List[str]) -> Dict[str, Quote]:
    """
    批量获取股票/基金实时行情。

    Args:
        symbols: 证券代码列表 ["000001.SZ", "600000.SH", "159919"]

    Returns:
        {原始symbol: Quote} 字典

    Examples:
        >>> quotes = get_stock_realtime_batch(["000001.SZ", "600000.SH"])
        >>> for sym, q in quotes.items():
        ...     print(sym, q.last_price)
    """
    if not symbols:
        return {}

    # 构建请求参数和映射
    parts = []
    sym_map = {}  # tencent_prefix → original_symbol
    for s in symbols:
        s = s.strip()
        if not s:
            continue
        tc = _symbol_to_tencent(s)
        if tc:
            parts.append(tc)
            sym_map[tc] = s

    if not parts:
        return {}

    code_list = ",".join(parts)
    js_result = _http_get(code_list)
    if not js_result:
        return {}

    result = {}
    try:
        cleaned = re.sub(r'\s+', '', js_result)
        lines = cleaned.split(";")
        for line in lines:
            if not line.strip():
                continue
            # 提取 tencent 前缀
            for tc, orig in sym_map.items():
                if tc in line.lower():
                    q = _parse_quote(line)
                    if q:
                        q.symbol = orig  # 恢复用户输入的原始代码
                        result[orig] = q
                    break
    except Exception:
        pass

    return result
