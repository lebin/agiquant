#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tencent_utils.py

"""
腾讯证券行情工具 - 获取 A 股（基金）实盘行情

对应 Java: cn.tsquant.invest.data.utils.TencentUtils

数据接口:
    https://web.sqt.gtimg.cn/utf8/q=sh600011,sz000001?r=0.3757

返回数据参考（股票）:
    v_sh600011="1~华能国际~600011~8.63~8.73~8.68~543957~217608~326349~
    8.62~...~20240227155922~-0.10~-1.15~32最高8.79~33最低8.55~
    8.63/543957/469062824~543957~46906~38换手0.49~..."

~分隔字段索引（股票 & 基金共用）:
    [1]  名称           [2]  代码
    [3]  最新价         [4]  昨收
    [5]  今开           [30] 日期时间 (yyyymmddHHMMSS)
    [33] 最高           [34] 最低
    [36] 成交量(手)     [38] 换手率(%*100)
    [57] 成交金额(元)   [72] 流通股本(股)

设计原则:
- 不依赖第三方 SDK（仅用 requests）
- 使用共享 Quotation 数据模型
- 股票和 ETF 用同一接口，字段映射一致
"""

import random
import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
from typing import List, Optional

import requests

from src.core.data.quotation import Quotation, ZERO, YB, WF1, _dec, _calc_rate
from src.core.utils.logger import logger
from src.core.utils.constants import HTTP_USER_AGENT

# ==================== 常量 ====================

LAST_QUOTE_URL = "https://web.sqt.gtimg.cn/utf8/q=CODELIST?r=RANDOM"
REQUEST_TIMEOUT = 5

# ~ 分隔字段索引（股票 & 基金公用）
IDX_NAME = 1
IDX_CODE = 2
IDX_PRICE = 3         # 最新价
IDX_PRE_CLOSE = 4     # 昨收
IDX_OPEN = 5          # 今开
IDX_DATE = 30         # 日期时间 yyyymmddHHMMSS
IDX_HIGHEST = 33      # 最高
IDX_LOWEST = 34       # 最低
IDX_TURNOVER_VOLUME = 36   # 成交量（手）
IDX_TURNOVER_RATE = 38     # 换手率（百分比*100，需/YB）
IDX_TURNOVER_AMOUNT = 57   # 成交金额（元）
IDX_HOLDING_VOLUME = 72    # 流通股本（股）

# 前缀映射
PREFIX_MAP = {"SH": "sh", "SZ": "sz", "BJ": "bj"}


# ==================== HTTP 请求 ====================

def _req_tencent(code_list: str) -> Optional[str]:
    """请求腾讯行情接口（带重试：2s → 5s）"""
    url = LAST_QUOTE_URL.replace("CODELIST", code_list).replace("RANDOM", str(random.random()))

    def _fetch(connect_timeout: int, read_timeout: int) -> Optional[str]:
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": HTTP_USER_AGENT},
                stream=True,
                timeout=(connect_timeout, read_timeout),
            )
            resp.raise_for_status()
            return resp.content.decode("utf-8", errors="replace")
        except requests.RequestException as e:
            logger.error(f"腾讯API请求异常(timeout={connect_timeout}/{read_timeout}): {e}")
        return None

    result = _fetch(3, 2)
    if result is None:
        result = _fetch(3, 5)
    return result


# ==================== 解析 ====================

def _parse_date(date_str: str) -> datetime:
    """解析腾讯日期格式: 20260525161427 → datetime"""
    try:
        return datetime.strptime(date_str.strip(), "%Y%m%d%H%M%S")
    except Exception:
        return datetime.now()


def _parse_stock_type(code: str) -> str:
    """
    判断证券类型: 股票(s) 还是 基金/ETF(d)

    对应 Java: StockInfoUtils.isStock(secCode)
    """
    etf_prefixes = ("159", "510", "511", "512", "513", "514", "515", "516", "517", "518", "588")
    lof_prefixes = ("160", "161", "162", "163", "164", "165", "166", "167", "168", "169",
                    "501", "502", "506")
    if any(code.startswith(p) for p in etf_prefixes + lof_prefixes):
        return "d"
    return "s"


def _convert_stock_quotation(line: str) -> Optional[Quotation]:
    """
    解析腾讯股票/基金行情数据

    对应 Java: TencentUtils.convertStockQuotation()
    """
    try:
        # 取引号内容: v_sh600011="..." → "..."
        start = line.find('"')
        end = line.rfind('"')
        if start == -1 or end == -1 or start == end:
            return None
        data = line[start + 1:end]

        d = data.split("~")
        if len(d) <= IDX_HOLDING_VOLUME:
            logger.warning(f"腾讯数据字段不足: len={len(d)}, need>{IDX_HOLDING_VOLUME}")
            return None

        sec_code = d[IDX_CODE]
        is_688 = sec_code.startswith("688")  # 科创板，成交量需/YB

        q = Quotation()
        q.date = _parse_date(d[IDX_DATE])
        q.sec_type = _parse_stock_type(sec_code)
        q.sec_code = sec_code
        q.name = d[IDX_NAME]

        # ---- 价格 ----
        q.price = _dec(d[IDX_PRICE])
        q.open = _dec(d[IDX_OPEN])
        q.highest = _dec(d[IDX_HIGHEST])
        q.lowest = _dec(d[IDX_LOWEST])
        q.close = _dec(d[IDX_PRICE])
        q.pre_close = _dec(d[IDX_PRE_CLOSE])

        # ---- 流通股本: 股 → 手 (/100)，scale=4  ----
        q.holding_volume = (_dec(d[IDX_HOLDING_VOLUME]) / YB).quantize(
            Decimal("0.0001"), ROUND_HALF_UP)

        # ---- 成交量: 科创板需 /100 ----
        if is_688:
            q.turnover_volume = (_dec(d[IDX_TURNOVER_VOLUME]) / YB).quantize(
                Decimal("1"), ROUND_HALF_UP)
        else:
            q.turnover_volume = _dec(d[IDX_TURNOVER_VOLUME], 0)

        # ---- 成交金额: 元 → 万元 (/10000) ----
        q.turnover_amount = (_dec(d[IDX_TURNOVER_AMOUNT]) / WF1).quantize(
            Decimal("1"), ROUND_HALF_UP)

        # ---- 换手率: 百分比*100 → 小数 (/100)，scale=4 ----
        q.turnover_rate = (_dec(d[IDX_TURNOVER_RATE]) / YB).quantize(
            Decimal("0.0001"), ROUND_HALF_UP)

        # ---- 中间价 = (最高 + 最低) / 2 ----
        hl = q.highest + q.lowest
        scale = max(abs(hl.as_tuple().exponent), 0) if hl.as_tuple().exponent < 0 else 0
        q.middle = (hl / Decimal("2")).quantize(
            Decimal("1") if scale == 0 else Decimal("0.1") ** scale, ROUND_DOWN)

        return q
    except Exception as e:
        logger.error(f"解析腾讯行情失败: {e}")
        return None


def _init_stock_quotation(q: Quotation):
    """
    初始化行情衍生字段

    对应 Java: TencentUtils.initStockQuotation()

    注: pre_average 为空时尝试从历史 K 线获取的逻辑暂未实现，
        可通过 LastKlineUtil 扩展。
    """
    if q.pre_average == 0:
        q.pre_average = q.pre_close

    q.reset_highest_and_lowest()
    q.compute_average_price()
    q.compute_derived_fields()
    q.compute_holding_info_by_turnover_rate()


# ==================== 公共接口 ====================

def get_last_stock_quotation(sec_codes: List[str]) -> List[Quotation]:
    """
    获取股票/基金最新行情

    对应 Java: TencentUtils.getLastStockQuotation(String[] secCodes)

    支持多种输入格式:
    - 带腾讯前缀: "sh600011", "sz000415", "sz159949"
    - 带交易所后缀: "000001.SZ", "600000.SH", "000001.SZSE", "600000.SSE"
    - 纯数字代码: "000001", "600000"（按首位数字推导交易所）
    - 带基金前缀: "159949" → "sz159949"

    Args:
        sec_codes: 证券代码列表

    Returns:
        Quotation 列表
    """
    if not sec_codes:
        return []

    parts = []
    for sym in sec_codes:
        sym = sym.strip()
        if not sym:
            continue

        # 检测是否已有小写前缀（如 "sh600011"）
        if re.match(r'^[a-z]{2}\d', sym, re.IGNORECASE):
            parts.append(sym.lower())
            continue

        # 带交易所后缀格式: "000001.SZ", "600000.SH", "000001.SZSE"
        if "." in sym:
            code, ex_suffix = sym.split(".", 1)
            ex_suffix = ex_suffix.upper()
            # 长交易所名 → 短前缀: SZSE→SZ, SSE→SH, BSE→BJ
            exchange_short = {"SZSE": "SZ", "SSE": "SH", "BSE": "BJ"}.get(ex_suffix, ex_suffix)
            prefix = PREFIX_MAP.get(exchange_short, "")
            if prefix and code:
                parts.append(f"{prefix}{code}")
                continue
            # 无法映射，去掉后缀后用代码推测
            sym = code

        # 纯代码，通过 symbol_manager 获取交易所前缀
        try:
            from src.api.symbol_api import symbol_manager
            info = symbol_manager.parse_symbol(sym)
            ex = info.get("exchange", "").upper()
            prefix = PREFIX_MAP.get(ex, "")
            if prefix:
                parts.append(f"{prefix}{info.get('code', sym)}")
            else:
                logger.warning(f"无法确定{sym}的交易所前缀，跳过")
        except Exception:
            # fallback: 按代码首位推断
            if sym.startswith(("6", "5")):
                parts.append(f"sh{sym}")
            elif sym.startswith(("0", "3", "1", "2")):
                parts.append(f"sz{sym}")
            elif sym.startswith(("8", "4")):
                parts.append(f"bj{sym}")

    if not parts:
        return []

    code_list = ",".join(parts)
    js_result = _req_tencent(code_list)
    if not js_result:
        return []

    results = []
    try:
        cleaned = re.sub(r'\s+', '', js_result)
        lines = cleaned.split(";")
        for line in lines:
            if not line.strip():
                continue
            q = _convert_stock_quotation(line)
            if q:
                _init_stock_quotation(q)
                results.append(q)
    except Exception as e:
        logger.error(f"解析腾讯返回数据失败: {e}")

    return results


def get_stock_quote_str(sec_code_str: str) -> List[Quotation]:
    """逗号分隔字符串批量获取股票行情"""
    return get_last_stock_quotation(
        [c.strip() for c in sec_code_str.split(",") if c.strip()])
