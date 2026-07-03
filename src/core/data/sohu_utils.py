#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/sohu_utils.py

"""
搜狐行情工具 - 获取股指实盘行情

对应 Java: cn.tsquant.invest.data.utils.SohuUtils

数据接口:
    https://q.stock.sohu.com/zs/zs-2.html
    
返回数据参考:
    ['indexlist',['zs_000001','上证指数','4027.74','-30.04','-0.74%','556043',
    '662918577','136388787','--','4015.06','4078.93','4044.83','4058']]

字段索引:
    [0] 指数代码    [1] 指数名称    [2] 当前价    [6] 总手
    [7] 成交金额    [9] 今低       [10] 今高    [11] 今开盘
    [12] 昨收盘

设计原则:
- 不依赖第三方 SDK（仅用标准库）
- 使用共享 Quotation 数据模型
- 一次请求获取所有指数行情
"""

import re
import time
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
from typing import List, Optional
from urllib import request as urllib_request

from src.core.data.local_data import data_date_mgr
from src.core.data.quotation import Quotation, ZERO, YB, WF1, _dec, _calc_rate
from src.core.utils.logger import logger
from src.core.utils.constants import HTTP_USER_AGENT

# ==================== 常量 ====================

ZS_QUOTE_URL = "https://q.stock.sohu.com/zs/zs-2.html"
REQUEST_TIMEOUT = 6

# 索引
IDX_IDX_CODE = 0
IDX_IDX_NAME = 1
IDX_PRICE = 2
IDX_TURNOVER_VOLUME = 6   # 总手
IDX_TURNOVER_AMOUNT = 7   # 成交金额（元）
IDX_LOWEST = 9
IDX_HIGHEST = 10
IDX_OPEN = 11
IDX_PRE_CLOSE = 12


# ==================== HTTP 请求 ====================

def _req_sohu() -> str:
    """请求搜狐指数行情接口（urllib 实现，避免 requests 代理/连接池兼容问题）"""
    try:
        req = urllib_request.Request(
            ZS_QUOTE_URL, 
            headers={
                'User-Agent': HTTP_USER_AGENT,
                'Referer': 'https://q.stock.sohu.com/',
            }
        )
        with urllib_request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status == 200:
                raw = resp.read()
                # 搜狐返回 gbk 编码
                try:
                    return raw.decode('gbk')
                except UnicodeDecodeError:
                    return raw.decode('utf-8', errors='replace')
            logger.error(f"搜狐API请求失败, status={resp.status}")
    except Exception as e:
        logger.error(f"搜狐API请求异常: {e}")
    return ""


# PEAK_ODIA time 正则: ['time',['2026','06','30','15','00','55']]
_PEAK_TIME_PATTERN = re.compile(
    r"PEAK_ODIA\(\['time',\['(\d{4})','(\d{2})','(\d{2})','(\d{2})','(\d{2})','(\d{2})'\]\]\)"
)


def _extract_quote_time(html: str) -> Optional[datetime]:
    """从搜狐 HTML 中提取行情最后更新时间"""
    m = _PEAK_TIME_PATTERN.search(html)
    if m:
        try:
            return datetime(*map(int, m.groups()))
        except ValueError:
            pass
    return None


# ==================== 解析 ====================

def _convert_index_quotation(item: str, quote_time: Optional[datetime] = None) -> Quotation:
    """
    解析单条指数行情数据

    对应 Java: SohuUtils.getAllZsRealQuotation() 内循环
    """
    # 清洗: 去掉引号和方括号
    cleaned = item.replace("'", "").replace("[", "")
    d = cleaned.split(",")

    if len(d) < 13:
        logger.warning(f"搜狐指数数据字段不足: len={len(d)}, item={item[:80]}")
        return None

    q = Quotation()
    # 优先使用搜狐返回的行情更新时间，回退到国内最后交易日收盘时间
    q.date = quote_time or data_date_mgr.get_last_trade_day_close_time()
    q.exchange = "idx"
    q.sec_type = "i"
    q.sec_code = d[IDX_IDX_CODE]
    q.name = d[IDX_IDX_NAME]

    # 价格
    q.price = _dec(d[IDX_PRICE])
    q.open = _dec(d[IDX_OPEN])
    q.highest = _dec(d[IDX_HIGHEST])
    q.lowest = _dec(d[IDX_LOWEST])
    q.close = _dec(d[IDX_PRICE])
    q.pre_close = _dec(d[IDX_PRE_CLOSE])

    # 量能：成交量单位已经是"手"，不需要转换
    q.turnover_volume = _dec(d[IDX_TURNOVER_VOLUME], 0)
    # 成交金额：元 → 万元
    q.turnover_amount = (_dec(d[IDX_TURNOVER_AMOUNT]) / WF1).quantize(Decimal("1"), ROUND_HALF_UP)

    # 涨跌和振动（直接用公式，不调用 compute_derived_fields）
    q.change_value = q.close - q.pre_close
    q.vibrate_value = q.highest - q.lowest

    # 中间价 = (最高 + 最低) / 2
    hl = q.highest + q.lowest
    scale = max(abs(hl.as_tuple().exponent), 0) if hl.as_tuple().exponent < 0 else 0
    q.middle = (hl / Decimal("2")).quantize(
        Decimal("1") if scale == 0 else Decimal("0.1") ** scale, ROUND_DOWN
    )

    # 均价 = (最高 + 最低 + 开盘 + 收盘) / 4
    q.average = ((q.highest + q.lowest + q.open + q.close) / Decimal("4")).quantize(
        Decimal("0.01"), ROUND_HALF_UP
    )

    return q


# ==================== 缓存 (1分钟有效) ====================

# 缓存: { sec_code: Quotation }
_zs_quotation_cache: Optional[dict] = None
_zs_cache_time: float = 0.0
_ZS_CACHE_TTL = 60  # 秒


def _get_cached_index_quotations() -> List[Quotation]:
    """获取缓存的指数行情，过期自动刷新"""
    global _zs_quotation_cache, _zs_cache_time
    now = time.time()
    if _zs_quotation_cache is not None and (now - _zs_cache_time) < _ZS_CACHE_TTL:
        return list(_zs_quotation_cache.values())
    quotes = _fetch_all_index_quotation()
    if quotes:
        _zs_quotation_cache = {q.sec_code: q for q in quotes}
        _zs_cache_time = now
    return quotes


# ==================== 公共接口 ====================

def get_all_index_quotation() -> List[Quotation]:
    """
    获取所有指数实盘行情（带1分钟缓存）

    对应 Java: SohuUtils.getAllZsRealQuotation()

    Returns:
        Quotation 列表，包含上证指数、深证成指等
    """
    return _get_cached_index_quotations()


def _fetch_all_index_quotation() -> List[Quotation]:
    """
    实际请求搜狐接口获取所有指数行情（无缓存）

    对应 Java: SohuUtils.getAllZsRealQuotation()
    """
    datas = _req_sohu()
    if not datas:
        return []

    # 提取行情最新更新时间（HTML 中 PEAK_ODIA time 脚本）
    quote_time = _extract_quote_time(datas)

    prefix = "['indexlist',"
    prefix_len = len(prefix)

    if prefix not in datas:
        logger.warning("搜狐返回数据格式异常，未找到 indexlist")
        return []

    try:
        start = datas.index(prefix) + prefix_len
        end = datas.index("']])") + 1
        datas = datas[start:end]

        results = []
        arr = datas.split("],")
        for item in arr:
            q = _convert_index_quotation(item, quote_time)
            if q:
                results.append(q)
        return results
    except Exception as e:
        logger.error(f"解析搜狐指数行情失败: {e}")
        return []
