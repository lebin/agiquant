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

import json
import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional

import pandas as pd
import requests

from src.core.data.quotation import Quotation, ZERO, YB, WF1, _calc_rate, _dec
from src.core.utils.logger import logger
from src.core.utils.constants import HTTP_USER_AGENT

# ==================== 常量 ====================

LAST_QUOTE_URL = "http://hq.sinajs.cn/list="
SINA_REFERER = "https://finance.sina.com.cn/"
SINA_FUTURES_PREFIX = "nf_"
REQUEST_TIMEOUT = 6
DEFAULT_SCALE = 2       # 默认价格小数位（股票）
FUTURE_DEFAULT_SCALE = 1  # 期货默认价格小数位（无配置时）


# ==================== HTTP 请求 ====================

def _req_sina(params: str) -> Optional[str]:
    """请求新浪行情接口"""
    url = LAST_QUOTE_URL + params
    try:
        resp = requests.get(
            url,
            headers={
                "User-Agent": HTTP_USER_AGENT,
                "Referer": SINA_REFERER,
            },
            stream=True,
            timeout=(3, REQUEST_TIMEOUT),
        )
        resp.raise_for_status()
        return resp.content.decode("gbk", errors="replace")
    except requests.RequestException as e:
        logger.error(f"新浪API请求异常: {e}")
    return None


# ==================== 解析辅助 ====================

def _parse_datetime(date_s: str, time_s: str) -> datetime:
    """解析日期时间

    对应 Java: ReplaceUtil.toPureDateFormatStr(d[dtIdx] + d[tiIdx]) + DateUtil.parse(..., yyyyMMddHHmmss)

    Sina API 返回格式：
      - 非中金所: 日期 "2025-08-01" + 时间 "150000" (纯数字 HHmmss)
      - 中金所:   日期 "2025-08-01" + 时间 "15:00:00"
    统一去除所有非数字字符，再按 yyyyMMddHHmmss 解析
    """
    try:
        combined = date_s.strip().replace('"', '') + time_s.strip().replace('"', '')
        # 对应 Java toPureDateFormatStr: 去除所有非数字字符（- : 空格等）
        pure = "".join(ch for ch in combined if ch.isdigit())
        if len(pure) >= 14:
            return datetime.strptime(pure[:14], "%Y%m%d%H%M%S")
        elif len(pure) >= 8:
            return datetime.strptime(pure[:8], "%Y%m%d")
        else:
            logger.warning(f"日期时间解析失败: {date_s!r} + {time_s!r} → {pure!r}")
            return datetime.now()
    except Exception:
        logger.warning(f"日期时间解析异常: {date_s!r} + {time_s!r}")
        return datetime.now()


def get_price_scale(sec_code: str) -> int:
    """
    根据合约 tick_size 计算价格小数位数

    对应 Java: KlineCalculateUtils.getScale(FutureTemplate)

    规则（tick_size → scale）：
        tick >= 1.0    → scale=0   (整数，如国债期货)
        tick >= 0.1    → scale=1   (1位，如焦煤 0.5、焦炭 0.5)
        tick >= 0.01   → scale=2   (2位，如螺纹钢 1、豆粕 1)
        tick >= 0.001  → scale=3   (3位，如甲醇 1)
        tick >= 0.0001 → scale=4   (4位)
        其他           → scale=6

    Args:
        sec_code: 合约代码（如 "JM2609" 或 "jm2609.DCE"）

    Returns:
        价格小数位数
    """
    base_code = re.sub(r'\d+', '', sec_code.split(".")[0]).upper()
    try:
        from src.config.futures_config_manager import FuturesConfigManager
        manager = FuturesConfigManager()
        config = manager.get_config_by_code(base_code)
        if config:
            tick = config.get("tick_size", 1.0)
            if tick >= 1.0:
                return 0
            elif tick >= 0.1:
                return 1
            elif tick >= 0.01:
                return 2
            elif tick >= 0.001:
                return 3
            elif tick >= 0.0001:
                return 4
            else:
                return 6
    except Exception:
        pass
    return FUTURE_DEFAULT_SCALE


def _get_exchange_and_multiplier(sec_code: str) -> tuple:
    """
    获取交易所代码和合约乘数
    
    Returns:
        (exchange_str, multiplier_int)
    """
    base_code = re.sub(r'\d+', '', sec_code).upper()
    try:
        from src.config.futures_config_manager import FuturesConfigManager
        manager = FuturesConfigManager()
        config = manager.get_config_by_code(base_code)
        if config:
            exchange = config.get("exchange", "").upper()
            # 交易所缩写归一化：CFFEX→cffex, DCE→dce 等
            from src.core.utils.symbol_manager import SymbolManager
            sm = SymbolManager()
            exchange = sm.exchange_mapping.get(exchange, exchange).lower()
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
        price_scale = get_price_scale(sec_code)  # 根据 tick_size 动态计算精度
        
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
        q.date = _parse_datetime(d[dt_idx], d[ti_idx])
        q.exchange = exchange
        q.sec_type = "f"
        q.sec_code = sec_code
        
        # 价格（使用 tick_size 推导的精度，对应 Java setScale(scale, HALF_UP)）
        q.price = _dec(d[p_idx], price_scale)
        q.open = _dec(d[o_idx], price_scale)
        q.highest = _dec(d[h_idx], price_scale)
        q.lowest = _dec(d[l_idx], price_scale)
        q.close = _dec(d[c_idx], price_scale)
        q.average = _dec(d[a_idx], price_scale)
        q.pre_average = _dec(d[pa_idx], price_scale)
        q.pre_close = _dec(d[pc_idx], price_scale)
        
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
            from src.core.utils.symbol_manager import SymbolManager
            info = SymbolManager().parse_symbol(sec_code)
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

    对应 Java: SinaApiUtils.getLastFutureQuotation(String[] secCodes)

    兼容两种输入格式:
    - 纯合约代码: ["AU2404", "RM2405"]
    - 带交易所后缀: ["AU2404.SHFE", "jm2609.DCE"] （自动去除后缀）

    Args:
        sec_codes: 合约代码列表

    Returns:
        Quotation 列表
    """
    if not sec_codes:
        return []

    # 去除交易所后缀（如 .SHFE, .DCE）并用大写，保存映射以便恢复
    pure_codes = []
    code_map = {}  # uppercase_pure → original
    for c in sec_codes:
        if "." in c:
            code_parts = c.split(".")
            pure = code_parts[0].upper()
            code_map[pure] = c
        else:
            pure = c.upper()
            code_map[pure] = c
        pure_codes.append(pure)

    params = ",".join(f"{SINA_FUTURES_PREFIX}{c}" for c in pure_codes)
    js = _req_sina(params)
    if not js:
        return []

    quotes = _parse_result("f", pure_codes, js)
    # 恢复原始代码（含交易所后缀）
    for q in quotes:
        orig = code_map.get(q.sec_code.upper(), q.sec_code)
        q.sec_code = orig
    return quotes


def get_last_stock_quotation(sec_codes: List[str]) -> List[Quotation]:
    """
    获取股票/基金行情（新浪接口，备选）
    
    建议优先使用 tencent_utils（数据更全）
    
    Args:
        sec_codes: 证券代码（带交易所后缀），如 ["000001.SZ", "600010.SH"]
    """
    if not sec_codes:
        return []
    
    from src.core.utils.symbol_manager import SymbolManager
    sm = SymbolManager()
    
    parts = []
    codes = []
    prefix_map = {"SH": "sh", "SZ": "sz", "BJ": "bj"}
    for sym in sec_codes:
        try:
            info = sm.parse_symbol(sym)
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


# ==================== K线数据 ====================

KLINE_URL = (
    "https://money.finance.sina.com.cn/quotes_service/api/"
    "json_v2.php/CN_MarketData.getKLineData"
)

# 频率 → scale 参数映射（新浪K线接口）
_FREQ_TO_SCALE = {
    "1m": 1, "5m": 5, "15m": 15, "30m": 30,
    "1h": 60, "60m": 60,
    "1d": 240,
}


def _symbol_to_sina_kline(symbol: str) -> Optional[str]:
    """
    将标准化 symbol 转为新浪K线查询格式。

    Examples:
        000001.SZ → sz000001
        600000.SH → sh600000
        zs_000001.IDX → sh000001
    """
    if "." not in symbol:
        return None
    code, exchange = symbol.split(".", 1)
    exchange = exchange.upper()

    # 指数：根据代码前缀确定市场
    if exchange in ("IDX", "INDEX"):
        pure_code = code.replace('zs_', '')
        if pure_code.startswith("39"):
            return f"sz{pure_code}"
        elif pure_code.startswith("89"):
            return f"bj{pure_code}"
        else:
            # 00 开头及默认走上海
            return f"sh{pure_code}"

    # 股票/基金
    if exchange in ("SZSE", "SZ"):
        return f"sz{code}"
    elif exchange in ("SSE", "SH"):
        return f"sh{code}"
    elif exchange in ("BSE", "BJ"):
        return f"bj{code}"

    return None


def _req_sina_kline(symbol: str, scale: int, datalen: int = 10000) -> Optional[list]:
    """请求新浪K线接口，返回JSON解析后的列表（失败返回None）"""
    url = f"{KLINE_URL}?symbol={symbol}&scale={scale}&ma=no&datalen={datalen}"
    try:
        resp = requests.get(
            url,
            headers={
                "User-Agent": HTTP_USER_AGENT,
                "Referer": SINA_REFERER,
            },
            stream=True,
            timeout=(3, REQUEST_TIMEOUT),
        )
        resp.raise_for_status()
        text = resp.content.decode("utf-8", errors="replace")
        if not text or text.startswith("null") or text.startswith("None"):
            return None
        return json.loads(text)
    except requests.RequestException as e:
        logger.warning(f"新浪K线请求异常: symbol={symbol}, {e}")
    except json.JSONDecodeError as e:
        logger.warning(f"新浪K线JSON解析失败: symbol={symbol}, {e}")
    return None


def get_kline(symbol: str, frequency: str = "1d",
              data_length: int = 10000) -> pd.DataFrame:
    """
    通过新浪接口获取K线数据。

    Args:
        symbol: 标准化品种代码（如 000001.SZ, 600000.SH, zs_000001.IDX）
        frequency: K线周期（1d / 1h / 30m / 5m / 1m）
        data_length: 获取K线根数，默认 10000

    Returns:
        pd.DataFrame，datetime 为索引，列: open, high, low, close, volume, amount
    """
    sina_symbol = _symbol_to_sina_kline(symbol)
    if not sina_symbol:
        logger.warning(f"新浪K线不支持该品种格式: {symbol}")
        return pd.DataFrame()

    scale = _FREQ_TO_SCALE.get(frequency)
    if scale is None:
        logger.warning(f"新浪K线不支持的频率: {frequency}")
        return pd.DataFrame()

    raw = _req_sina_kline(sina_symbol, scale, data_length)
    if not raw:
        return pd.DataFrame()

    try:
        df = pd.DataFrame(raw)
        # Sina 字段: day, open, high, low, close, volume
        df.rename(columns={"day": "datetime"}, inplace=True)
        df["datetime"] = pd.to_datetime(df["datetime"])
        df.set_index("datetime", inplace=True)
        df.index.name = "datetime"

        # 数值转换
        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce")

        # 补充 amount（新浪K线不返回成交金额，需自主推算）
        # 使用均价而非收盘价，比 volume × close 更准确
        if ("amount" not in df.columns
                and "volume" in df.columns
                and "open" in df.columns
                and "close" in df.columns):
            from src.core.data.local_data.kline_convert import estimate_kline_amount
            df["amount"] = estimate_kline_amount(df, symbol)

        # 过滤成交量为 0 的无效K线
        if "volume" in df.columns:
            df = df[df["volume"] > 0]

        df = df.sort_index()
        return df
    except Exception as e:
        logger.warning(f"新浪K线数据解析失败 {symbol}: {e}")
        return pd.DataFrame()
