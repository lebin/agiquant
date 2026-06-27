#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/sina_utils.py

"""
新浪财经行情工具 - 获取国内期货实盘行情

对应 Java: cn.tsquant.invest.data.utils.SinaApiUtils

数据接口:
    http://hq.sinajs.cn/list=nf_AU2312,sz000001,sh600001
    需要 Referer: https://finance.sina.com.cn/

期货返回数据（非中金所）:
    var hq_str_nf_AU2312="黄金2312,023000,470.200,473.120,469.820,0.000,470.880,
    470.980,470.960,0.000,473.860,5,1,208582.000,81862,沪,黄金,2023-09-16,1,,,,,,,,,
    471.638,0.000,0,0.000,..."

期货返回数据（中金所 CFFEX）:
    6554.600,6594.600,6507.000,6542.800,133160,872650450.400,176823.000,
    6542.800,0.000,7179.200,5874.000,0.000,0.000,6538.000,6526.600,183162.000,
    6541.800,1,0.000,0,...2025-08-01,15:00:00,...

字段映射:
    非中金所(','分隔):  [0]名称 [1]时间 [2]开盘 [3]最高 [4]最低 [5]昨收 [6]买价 [7]卖价
                      [8]最新价 [9]结算价 [10]昨结算 [11]买量 [12]卖量 [13]持仓 [14]成交量
                      [15]交易所 [16]品种名 [17]日期 [27]最新平均价
    
    中金所(','分隔):    [0]开盘 [1]最高 [2]最低 [3]最新价 [4]成交量 [5]成交额 [6]持仓量
                      [7]最新价 [8]结算价 [9]昨结算 [13]昨结算 [14]前均 [36]日期 [37]时间
                      [48]最新平均价

设计原则:
- 不依赖第三方 SDK（仅用 requests）
- 使用共享 Quotation 数据模型
- 通过 futures_config_manager 获取合约乘数
"""

import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional

import requests

from src.core.data.quotation import Quotation, ZERO, YB, WF1, _calc_rate, _dec
from src.core.utils.logger import logger

# ==================== 常量 ====================

LAST_QUOTE_URL = "http://hq.sinajs.cn/list="
SINA_REFERER = "https://finance.sina.com.cn/"
SINA_FUTURES_PREFIX = "nf_"
REQUEST_TIMEOUT = 6
DEFAULT_SCALE = 2  # 默认价格小数位


# ==================== HTTP 请求 ====================

def _req_sina(params: str) -> Optional[str]:
    """请求新浪行情接口"""
    url = LAST_QUOTE_URL + params
    try:
        resp = requests.get(url, headers={"Referer": SINA_REFERER}, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            return resp.text
        logger.error(f"新浪API请求失败, status={resp.status_code}")
    except requests.RequestException as e:
        logger.error(f"新浪API请求异常: {e}")
    return None


# ==================== 解析辅助 ====================

def _parse_datetime(date_s: str, time_s: str = "15:00:00") -> datetime:
    """解析日期时间"""
    try:
        combined = date_s.strip().replace('"', '') + time_s.strip().replace('"', '')
        return datetime.strptime(combined, "%Y-%m-%d%H:%M:%S")
    except Exception:
        return datetime.now()


def _get_exchange_and_multiplier(sec_code: str) -> tuple:
    """
    获取交易所代码和合约乘数
    
    Returns:
        (exchange_str, multiplier_int)
    """
    base_code = re.sub(r'\d+', '', sec_code).upper()
    try:
        from src.config.futures_config_manager import FuturesConfigManager
        from src.core.utils.symbol_manager import symbol_manager
        manager = FuturesConfigManager()
        config = manager.get_config_by_code(base_code)
        if config:
            exchange = config.get("exchange", "").upper()
            exchange = symbol_manager.exchange_mapping.get(exchange, exchange).lower()
            multiplier = manager.get_contract_multiplier(base_code)
            return exchange, multiplier
    except Exception:
        pass
    return "", 10


# ==================== 期货行情解析 ====================

def _convert_future_quotation(sec_code: str, data: str) -> Optional[Quotation]:
    """
    解析新浪期货行情数据
    
    同 Java: SinaApiUtils.convertFutureQuotation()
    """
    try:
        data = data.strip().strip('"')
        d = data.split(",")
        
        exchange, contract_multiplier = _get_exchange_and_multiplier(sec_code)
        is_cffex = (exchange == "cffex")
        
        if is_cffex:
            # 中金所索引
            dt_idx, ti_idx = 36, 37
            p_idx, o_idx, h_idx, l_idx, c_idx = 3, 0, 1, 2, 3
            a_idx, pa_idx, pc_idx = 48, 14, 13
            hv_idx, tv_idx = 6, 4
        else:
            # 非中金所索引
            dt_idx, ti_idx = 17, 1
            p_idx, o_idx, h_idx, l_idx, c_idx = 8, 2, 3, 4, 8
            a_idx, pa_idx, pc_idx = 27, 10, 10
            hv_idx, tv_idx = 13, 14
        
        max_idx = max(dt_idx, ti_idx, p_idx, o_idx, h_idx, l_idx, c_idx, a_idx, pa_idx, pc_idx, hv_idx, tv_idx)
        if len(d) <= max_idx:
            logger.warning(f"新浪期货数据字段不足: {sec_code}, len={len(d)}, need>{max_idx}")
            return None
        
        q = Quotation()
        q.date = _parse_datetime(d[dt_idx], d[ti_idx] if not is_cffex else "15:00:00")
        q.exchange = exchange
        q.sec_type = "f"
        q.sec_code = sec_code
        
        # 价格
        q.price = _dec(d[p_idx], DEFAULT_SCALE)
        q.open = _dec(d[o_idx], DEFAULT_SCALE)
        q.highest = _dec(d[h_idx], DEFAULT_SCALE)
        q.lowest = _dec(d[l_idx], DEFAULT_SCALE)
        q.close = _dec(d[c_idx], DEFAULT_SCALE)
        q.average = _dec(d[a_idx], DEFAULT_SCALE)
        q.pre_average = _dec(d[pa_idx], DEFAULT_SCALE)
        q.pre_close = _dec(d[pc_idx], DEFAULT_SCALE)
        
        # 量能
        q.holding_volume = _dec(d[hv_idx], 0)
        q.turnover_volume = _dec(d[tv_idx], 0)
        
        # 成交金额 = 成交量 * 均价 * 合约乘数
        multiplier = Decimal(str(contract_multiplier))
        q.turnover_amount = (q.turnover_volume * q.average * multiplier).quantize(Decimal("0.01"), ROUND_HALF_UP)
        q.holding_amount = (q.holding_volume * q.average * multiplier).quantize(Decimal("0.01"), ROUND_HALF_UP)
        q.turnover_rate = _calc_rate(q.turnover_volume, q.holding_volume)
        
        q.reset_highest_and_lowest()
        q.compute_derived_fields()
        
        return q
    except Exception as e:
        logger.error(f"解析新浪期货行情失败: {sec_code}, {e}")
        return None


# ==================== 股票行情解析（备用） ====================

def _convert_stock_quotation(sec_code: str, data: str) -> Optional[Quotation]:
    """
    解析新浪股票行情数据（备用，建议优先使用 TencentUtils）
    
    对应 Java: SinaApiUtils.convertStockQuotation()
    
    数据格式: [0]名称 [1]今开 [2]昨收 [3]最新 [4]最高 [5]最低 [6]买价 [7]卖价
             [8]成交量(股) [9]成交额 [10-19]买盘 [20-29]卖盘 [30]日期 [31]时间
    """
    try:
        data = data.strip().strip('"')
        d = data.split(",")
        if len(d) < 32:
            logger.warning(f"新浪股票数据字段不足: {sec_code}, len={len(d)}")
            return None
        
        q = Quotation()
        q.date = _parse_datetime(d[30], d[31])
        q.sec_code = sec_code
        q.name = d[0].strip()
        
        q.price = _dec(d[3])
        q.open = _dec(d[1])
        q.highest = _dec(d[4])
        q.lowest = _dec(d[5])
        q.close = _dec(d[3])
        q.pre_close = _dec(d[2])
        
        # 成交量(股) → 手 (/100)
        q.turnover_volume = (_dec(d[8]) / YB).quantize(Decimal("1"), ROUND_HALF_UP)
        q.turnover_amount = _dec(d[9])
        
        # 取名称/交易所/类型
        try:
            from src.core.utils.symbol_manager import symbol_manager
            info = symbol_manager.parse_symbol(sec_code)
            q.exchange = info.get("exchange", "").lower()
            q.name = info.get("name", q.name)
            if info.get("type") == "fund":
                q.sec_type = "d"
            else:
                q.sec_type = "s"
        except Exception:
            q.sec_type = "s"
        
        q.pre_average = q.pre_close
        q.holding_volume = q.turnover_volume
        q.holding_amount = q.turnover_amount
        q.turnover_rate = _calc_rate(q.turnover_volume, q.holding_volume)
        
        q.compute_average_price()
        q.compute_derived_fields()
        
        return q
    except Exception as e:
        logger.error(f"解析新浪股票行情失败: {sec_code}, {e}")
        return None


# ==================== 公共接口 ====================

def get_last_future_quotation(sec_codes: List[str]) -> List[Quotation]:
    """
    获取国内期货最新行情
    
    Args:
        sec_codes: 合约代码列表，如 ["AU2404", "RM2405"]
    
    Returns:
        Quotation 列表
    """
    if not sec_codes:
        return []
    params = ",".join(f"{SINA_FUTURES_PREFIX}{c.upper()}" for c in sec_codes)
    js = _req_sina(params)
    return _parse_result("f", sec_codes, js) if js else []


def get_last_stock_quotation(sec_codes: List[str]) -> List[Quotation]:
    """
    获取股票/基金行情（新浪接口，备选）
    
    建议优先使用 tencent_utils（数据更全）
    
    Args:
        sec_codes: 证券代码（带交易所后缀），如 ["000001.SZ", "600010.SH"]
    """
    if not sec_codes:
        return []
    
    from src.core.utils.symbol_manager import symbol_manager
    
    parts = []
    codes = []
    prefix_map = {"SH": "sh", "SZ": "sz", "BJ": "bj"}
    for sym in sec_codes:
        try:
            info = symbol_manager.parse_symbol(sym)
            ex = info.get("exchange", "").upper()
            prefix = prefix_map.get(ex, ex.lower())
            code = info.get("code", sym)
            parts.append(f"{prefix}{code}")
            codes.append(code)
        except Exception:
            codes.append(sym)
    
    if not parts:
        return []
    
    js = _req_sina(",".join(parts))
    return _parse_result("s", codes, js) if js else []


def _parse_result(sec_type: str, sec_codes: List[str], js_result: str) -> List[Quotation]:
    """将新浪 JS 文本解析为 Quotation 列表"""
    results = []
    try:
        cleaned = re.sub(r'\s+', '', js_result)
        lines = cleaned.split(";")
        
        for i, code in enumerate(sec_codes):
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
            
            q = _convert_future_quotation(code, data) if sec_type == "f" else _convert_stock_quotation(code, data)
            if q:
                results.append(q)
    except Exception as e:
        logger.error(f"parseResult 失败: {e}")
    return results


# ==================== 便捷接口 ====================

def get_futures_quote_str(sec_code_str: str) -> List[Quotation]:
    """逗号分隔字符串批量获取期货行情"""
    return get_last_future_quotation([c.strip() for c in sec_code_str.split(",") if c.strip()])


def get_stock_quote_str(sec_code_str: str) -> List[Quotation]:
    """逗号分隔字符串批量获取股票行情"""
    return get_last_stock_quotation([c.strip() for c in sec_code_str.split(",") if c.strip()])
