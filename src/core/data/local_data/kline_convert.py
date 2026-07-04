#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/kline_convert.py

"""
K线数据转换与生成工具

基于 Java KlineDataUtils + KlineConvertUtils 翻译。

功能：
1. 解析各交易所下载的原始数据文件
2. 转换为统一格式的K线CSV文件
3. 按证券代码拆分为独立文件
4. 生成最终 {DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv 文件

输出CSV格式（遵循《本地K线数据使用规范》）：
日期,代码,交易所,前收,前均,开盘,最高,最低,收盘,平均,涨跌,均价涨跌,
换手率,成交量,持仓量,仓差,成交金额,持仓市值,涨跌幅度,均价涨跌幅度,
振动价格,振动幅度,secType,period

设计原则：
- 不导入第三方数据源SDK
- 使用pandas读写CSV
- 按日期去重追加
"""

import os
import re
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from collections import defaultdict

import pandas as pd

from src.config.settings import settings
from src.core.utils.logger import logger

# ============================================================
# 常量
# ============================================================

# 原始数据根目录（与Java中对应，使用settings.DATA_ROOT）
ORIGINAL_DATA_ROOT = os.path.join(settings.DATA_ROOT, "original")

# 输出CSV表头（遵循规范）
KLINE_CSV_HEADER = [
    "日期", "代码", "交易所", "前收", "前均", "开盘", "最高", "最低", "收盘", "平均",
    "涨跌", "均价涨跌", "换手率", "成交量", "持仓量", "仓差", "成交金额", "持仓市值",
    "涨跌幅度", "均价涨跌幅度", "振动价格", "振动幅度", "secType", "period"
]

# 禁止交易的期货品种
FORBIDDEN_CODES = {
    "ZC", "RS", "WH", "PM", "RI", "LR", "JR",
    "fb", "bb", "wr", "bc", "rr", "ad"
}

# 新上市期货品种
NEW_CODES_F = {"PR", "lg", "ps", "ad", "op"}

# 股指期货品种
CFFEX_GZ_CODES = {"IM", "IC", "IF", "IH"}

# 特殊换月品种
INE_HY_CODES = {"lu", "ec"}
GFEX_HY_CODES = {"lc"}

# INE品种代码（在SHFE数据中需要排除，对应 Java CommConstant.INE_PRODUCT_CODES）
INE_PRODUCT_CODES = {"SC", "NR", "LU", "BC", "EC"}

# 期货合约代码模式（用于CFFEX校验，对应 Java CommConstant.FUTURE_PATTERN）
FUTURE_PATTERN = re.compile(r'^[A-Za-z]+\d+$')

def parse_trade_unit_str(tu_str: str) -> int:
    """
    解析交易单位字符串，提取合约乘数。

    从 future_config.csv 的「交易单位」列读取，
    如 'TON50' → 50, 'KG15' → 15, 'P300' → 300, 'BY10000' → 10000。

    Args:
        tu_str: 交易单位字符串，如 'TON50', 'KG15', 'B1000'

    Returns:
        合约乘数（每手基础单位数量）
    """
    if not tu_str or not isinstance(tu_str, str):
        return 1
    m = re.search(r'(\d+)$', tu_str.strip())
    return int(m.group(1)) if m else 1


def _load_trade_units_from_csv() -> Dict[str, int]:
    """
    从 data/base/future_config.csv 加载品种代码 → 合约乘数映射。

    不写死任何品种的乘数，全部动态从 CSV 计算。
    """
    import csv as _csv
    config_path = Path(settings.DATA_ROOT).expanduser() / "base" / "future_config.csv"
    result: Dict[str, int] = {}
    if not config_path.exists():
        logger.warning(f"期货配置文件不存在: {config_path}")
        return result
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            reader = _csv.DictReader(f)
            for row in reader:
                code = (row.get('品种代码') or '').strip().upper()
                tu_str = (row.get('交易单位') or '').strip()
                if code and tu_str:
                    result[code] = parse_trade_unit_str(tu_str)
        logger.info(f"从CSV加载合约乘数: {len(result)} 个品种")
    except Exception as e:
        logger.warning(f"加载合约乘数失败: {e}")
    return result


# 模块级缓存
_TRADE_UNIT_CACHE: Optional[Dict[str, int]] = None


def invalidate_trade_unit_cache():
    """清除合约乘数缓存（CSV变更后调用）"""
    global _TRADE_UNIT_CACHE
    _TRADE_UNIT_CACHE = None


# ============================================================
# 字符串处理工具（对应 Java ReplaceUtil）
# ============================================================

def replace_all_space_and_dot(s: str) -> str:
    """去除所有空格和逗号（对应 ReplaceUtil.replaceAllSpaceAndDot）"""
    if not s:
        return s
    return re.sub(r'[,\s]', '', s.strip())


def replace_all_space(s: str) -> str:
    """去除所有空格（对应 ReplaceUtil.replaceAllSpace）"""
    if not s:
        return s
    return re.sub(r'\s+', '', s.strip())


def replace_all_dot(s: str) -> str:
    """去除所有逗号（对应 ReplaceUtil.replaceAllDot）"""
    if not s:
        return s
    return s.strip().replace(',', '')


def is_blank_or_zero(val) -> bool:
    """判断值是否为空或为零（对应 KlineConvertUtils.isBlankOrZero）"""
    if val is None:
        return True
    s = str(val).strip().replace(',', '').replace(' ', '')
    if s == '' or s.lower() == 'null' or s == '0' or s == '0.00' or s == '--' or s == '-':
        return True
    try:
        if float(s) == 0.0:
            return True
    except (ValueError, TypeError):
        return True
    return False


def is_delivery_month_too_long(trade_year: int, trade_month: int,
                                delivery_year: int, delivery_month: int) -> bool:
    """判断交割年月是否太长远（对应 TradeDayUtil.isDeliveryMonthTooLong）"""
    diff = delivery_year - trade_year
    if diff > 1:
        return True
    elif diff == 1 and ((delivery_month + 12) - trade_month > 12):
        return True
    return False


# ============================================================
# 期货模板缓存（对应 FutureUtils.getFutureTemplate / getFutureTemplateByContractCode）
# ============================================================

_future_template_cache: Dict[str, bool] = {}
_future_template_loaded = False


def _load_future_templates():
    """加载期货品种模板（从 future_config.csv）"""
    global _future_template_cache, _future_template_loaded
    if _future_template_loaded:
        return
    _future_template_loaded = True
    config_path = os.path.join(settings.DATA_ROOT, "base", "future_config.csv")
    if not os.path.exists(config_path):
        logger.warning(f"期货配置文件不存在: {config_path}")
        return
    try:
        import csv
        with open(config_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = (row.get('code') or row.get('品种代码') or '').strip().upper()
                if code:
                    _future_template_cache[code] = True
        logger.info(f"加载期货模板: {len(_future_template_cache)} 个品种")
    except Exception as e:
        logger.warning(f"加载期货配置失败: {e}")


def has_future_template(product_code: str) -> bool:
    """检查品种代码是否在期货模板中（对应 FutureUtils.getFutureTemplateByContractCode）"""
    _load_future_templates()
    return product_code.upper() in _future_template_cache


def clear_future_template_cache():
    """清除期货模板缓存（对应 FutureUtils.clearFutureTemplateCache）"""
    global _future_template_cache, _future_template_loaded
    _future_template_cache.clear()
    _future_template_loaded = False


# ============================================================
# 最后一根K线缓存（对应 LastKlineUtil）
# ============================================================

_last_kline_cache: Dict[str, float] = {}
_last_kline_loaded: set = set()


def _load_last_klines(exchange: str):
    """加载指定交易所的最后K线收盘价缓存
    
    转换过程中不预加载缓存（CSV最后一行是最终状态，不适合历史处理）。
    缓存由 _build_kline_dict 中的 add_last_close_to_cache 增量构建。
    """
    pass  # 不预加载，由转换过程增量构建


def _load_last_klines_from_code_dir(exchange: str):
    """从 code 目录加载最后K线收盘价"""
    base_dir = os.path.join(settings.DATA_ROOT, "code", "d", exchange.lower())
    if not os.path.isdir(base_dir):
        return
    for root, dirs, files in os.walk(base_dir):
        for f in files:
            if not f.endswith('_d.csv'):
                continue
            filepath = os.path.join(root, f)
            try:
                df = pd.read_csv(filepath, encoding='utf-8')
                if not df.empty and '代码' in df.columns and '收盘' in df.columns:
                    last_row = df.iloc[-1]
                    code = str(last_row['代码'])
                    close = _safe_float(last_row['收盘'])
                    if close > 0:
                        _last_kline_cache[f"{exchange}:{code}"] = close
            except Exception:
                pass


def get_last_close(exchange: str, code: str) -> Optional[float]:
    """获取最后交易日的收盘价（对应 LastKlineUtil.getLastDayKLine）"""
    _load_last_klines(exchange)
    return _last_kline_cache.get(f"{exchange}:{code}")


def add_last_close_to_cache(exchange: str, code: str, close: float):
    """添加到最后K线缓存（对应 LastKlineUtil.addLastDayKLineToCache）"""
    if close and close > 0:
        _last_kline_cache[f"{exchange}:{code}"] = close


def clear_last_kline_cache():
    """清除最后K线缓存（对应 LastKlineUtil.clearLastKLineCache）"""
    _last_kline_cache.clear()
    _last_kline_loaded.clear()


# ============================================================
# 路径工具
# ============================================================

from src.core.data.local_data.path_utils import get_download_base_dir


def get_code_data_dir(exchange: str, sub_dir: str) -> str:
    """品种数据目录"""
    return os.path.join(settings.DATA_ROOT, "code", "d", exchange.lower(), sub_dir)


def get_code_data_filepath(exchange: str, sub_dir: str, symbol: str) -> str:
    """品种CSV文件路径"""
    return os.path.join(get_code_data_dir(exchange, sub_dir), f"{symbol}_d.csv")


def get_last_data_filepath(exchange: str) -> str:
    """最后交易日数据文件路径"""
    return os.path.join(settings.DATA_ROOT, "last", f"lk_{exchange.lower()}_d.csv")


def get_last_date_klines_file() -> str:
    """交易所级别最后转换日期记录文件 (已统一到 data_date_mgr)"""
    from src.core.data.local_data import data_date_mgr
    return data_date_mgr.get_last_date_klines_file()


def get_last_download_klines_file() -> str:
    """品种级别最后下载日期记录文件 (已统一到 data_date_mgr)"""
    from src.core.data.local_data import data_date_mgr
    return data_date_mgr.get_last_download_klines_file()


# ============================================================
# 品种识别工具
# ============================================================

def get_sub_dir(code: str, exchange: str) -> str:
    """
    获取子目录名

    股票/指数：按代码前几位分组
    期货：取品种代码，CZCE/CFFEX 大写，其余小写
    """
    exchange = exchange.lower()
    if exchange == "idx":
        return code[:4]
    elif exchange in ("sse", "szse", "bse"):
        return code[:3]
    else:
        # 期货：取品种代码（去数字）
        # CZCE/CFFEX 合约代码如 CF609、IM2609 → 子目录 CF、IM（大写）
        # DCE/SHFE/INE/GFEX 合约代码如 m2605、rb2605 → 子目录 m、rb（小写）
        product = re.sub(r"\d+", "", code)
        if exchange in ("czce", "cffex"):
            return product.upper()
        else:
            return product.lower()


def to_month_code(code: str) -> str:
    """
    将完整合约代码转换为月份代码（用于文件名）

    4位数字格式（DCE/SHFE/INE/CFFEX/GFEX）:
      rb2605 → rb05, CF2505 → CF05, RB2501 → RB01
    3位数字格式（CZCE，最后2位为月份）:
      CF607 → CF07, AP610 → AP10, UR612 → UR12
    非期货代码（如股票代码600000、指数代码zs_000001）原样返回。

    股票代码为6位纯数字不会被误转。
    """
    # 4位数字：如 rb2605 → 取后2位 → rb05
    m = re.match(r'^([a-zA-Z]+)(\d{4})$', code)
    if m:
        return m.group(1) + m.group(2)[2:]
    # 3位数字（CZCE）：如 CF607 → 取后2位 → CF07
    m = re.match(r'^([a-zA-Z]+)(\d{3})$', code)
    if m:
        return m.group(1) + m.group(2)[1:]
    return code


def normalize_czce_code(code: str, date_str: str) -> str:
    """
    将CZCE的3位数字年月代码标准化为4位格式

    CZCE原始数据使用「品种+3位数字」编码，首位为年份末位，后2位为月份。
    例如 AP610 → AP2610（基于date_str 2026推断）。

    Args:
        code: CZCE原始代码，如 "AP610"
        date_str: 交易日期 YYYYMMDD，如 "20260701"，用于推断世纪

    Returns:
        标准化后的4位数字代码，如 "AP2610"；非3位格式则原样返回
    """
    m = re.match(r'^([a-zA-Z]+)(\d{3})$', code)
    if not m:
        return code

    product = m.group(1).upper()
    digits = m.group(2)
    year_digit = digits[0]       # 年份末位，如 "6"
    month = digits[1:]            # 2位月份，如 "10"

    # 用 date_str 的首2位年份确定世纪，与 date_str 保持同一十年
    date_year_2d = date_str[2:4]  # "26"
    year_2d = date_year_2d[0] + year_digit  # "2" + "6" = "26"

    return f"{product}{year_2d}{month}"


def get_product_code(code: str) -> str:
    """获取期货品种代码"""
    return re.sub(r"\d+", "", code)


def is_forbidden_code(product_code: str) -> bool:
    """是否禁止交易"""
    return product_code in FORBIDDEN_CODES


def get_delivery_info(code: str) -> Tuple[Optional[int], Optional[int]]:
    """
    获取期货交割年月信息
    返回 (delivery_year, delivery_month) 或 (None, None)
    """
    nums = re.findall(r"\d+", code)
    if len(nums) < 1:
        return None, None

    num = nums[0]
    if len(num) == 3:
        year = 2000 + int(num[:1])
        month = int(num[1:])
    elif len(num) == 4:
        year = 2000 + int(num[:2])
        month = int(num[2:])
    else:
        return None, None

    # 处理 year >= 2036 的修正：实际可能是 203x 而非 200x
    if year > 2030:
        year -= 100

    return year, month


def get_trade_unit(code: str) -> int:
    """
    获取合约乘数（每手对应多少基础单位）。

    - 期货：从 data/base/future_config.csv 读取交易单位并解析。
    - 股票/基金：默认 100 股/手。
    """
    global _TRADE_UNIT_CACHE
    # 去除交易所后缀（如 .SHFE、.DCE）
    if '.' in code:
        code = code.split('.', 1)[0]
    product = get_product_code(code).upper()
    if _TRADE_UNIT_CACHE is None:
        _TRADE_UNIT_CACHE = _load_trade_units_from_csv()
    if product in _TRADE_UNIT_CACHE:
        return _TRADE_UNIT_CACHE[product]
    # 非期货品种（股票、基金等）默认 100 股/手
    return 100


def estimate_kline_amount(df: pd.DataFrame, symbol: str = None) -> pd.Series:
    """
    估算K线DataFrame的成交金额（amount）列。

    原则上 amount 应从原始数据源获取，但部分数据源（如新浪K线、
    TickFlow）不提供 amount 字段，需要根据 OHLCV 推算。

    计算方式：
    - 均价 = (open + high + low + close) / 4
    - 股票/指数：amount = volume × 均价 （volume 为股数）
    - 期货：amount = volume × 均价 × 交易单位 （volume 为手数）

    Args:
        df: K线DataFrame（含 open/high/low/close/volume 列）
        symbol: 标准化品种代码（用于检测期货并获取交易单位），
                如 rb2610.SHFE，可选

    Returns:
        与 df 行数对应的 amount Series
    """
    import numpy as np

    if 'volume' not in df.columns:
        return pd.Series([0.0] * len(df), index=df.index, dtype=float)

    volume = pd.to_numeric(df['volume'], errors='coerce').fillna(0)

    # 计算均价：优先用 (open+high+low+close)/4
    ohlc_cols = ['open', 'high', 'low', 'close']
    if all(c in df.columns for c in ohlc_cols):
        avg_price = (pd.to_numeric(df['open'], errors='coerce').fillna(0) +
                     pd.to_numeric(df['high'], errors='coerce').fillna(0) +
                     pd.to_numeric(df['low'], errors='coerce').fillna(0) +
                     pd.to_numeric(df['close'], errors='coerce').fillna(0)) / 4
    elif 'close' in df.columns:
        avg_price = pd.to_numeric(df['close'], errors='coerce').fillna(0)
    else:
        avg_price = pd.Series([1.0] * len(df), index=df.index)

    # 判断是否期货：symbol 格式如 rb2610.SHFE
    multiplier = 1
    if symbol and '.' in symbol:
        exchange = symbol.split('.', 1)[1].upper()
        if exchange in ('SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX'):
            code = symbol.split('.', 1)[0]
            multiplier = get_trade_unit(code)

    amount = volume * avg_price * multiplier
    # 四舍五入到2位小数
    return amount.round(2)


# ============================================================
# 价格精度
# ============================================================

def get_price_scale(exchange: str, code: str) -> int:
    """获取价格精度（小数位数）"""
    product = get_product_code(code)
    return _PRODUCT_SCALE.get(product, 2)


_PRODUCT_SCALE = {
    "a": 0, "b": 0, "bb": 1, "c": 0, "cs": 0,
    "eb": 0, "eg": 0, "fb": 1, "i": 1, "j": 0,
    "jd": 0, "jm": 0, "l": 0, "lh": 0, "m": 0,
    "p": 0, "pg": 0, "pp": 0, "rr": 0, "y": 0,
    "CF": 0, "CJ": 0, "CY": 0, "FG": 0, "MA": 0,
    "OI": 0, "PF": 0, "PK": 0, "PX": 0, "RM": 0,
    "SA": 0, "SF": 0, "SH": 0, "SM": 0, "SR": 0,
    "TA": 0, "UR": 0, "ZC": 0,
    "AP": 0, "JR": 0, "LR": 0, "PM": 0, "PR": 0,
    "PL": 0, "RI": 0, "RS": 0, "WH": 0,
    "cu": 0, "al": 0, "zn": 0, "pb": 0, "ni": 0,
    "sn": 0, "au": 0, "ag": 0, "rb": 0, "wr": 0,
    "hc": 0, "ss": 0, "bu": 0, "ru": 0, "sp": 0,
    "fu": 0, "ao": 0, "br": 0,
    "sc": 1, "lu": 0, "nr": 0, "bc": 0, "ec": 1,
    "IC": 1, "IF": 1, "IH": 1, "IM": 1,
    "T": 3, "TF": 3, "TL": 3, "TS": 3,
    "lc": 0, "si": 0,
}


# ============================================================
# 原始数据解析 - 各交易所
# ============================================================

def parse_kline_dce(date_str: str, filepath: str) -> List[Dict]:
    """
    解析大商所(DCE)日线数据

    格式 (Tab分隔):
    商品名称\t合约名称\t开盘价\t最高价\t最低价\t收盘价\t前结算价\t结算价\t涨跌\t涨跌1\t成交量\t持仓量\t持仓量变化\t成交额
    """
    klines = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except Exception as e:
        logger.error(f"读取DCE文件失败: {filepath}, {e}")
        return klines

    if len(lines) < 2:
        return klines

    # 跳过头部（第一行）
    for i in range(1, len(lines)):
        line = lines[i].strip()
        # 跳过空行、汇总行、表头行（对应 Java: blank/"计"/"开"/"均价"）
        if not line or "计" in line or "开" in line or "均价" in line:
            continue

        # 拆分并过滤空白列，同时对每个非空列去除逗号
        # （对应 Java: 按\\t拆分 → 过滤空白列 → replaceAllDot）
        raw_cols = line.split("\t")
        cols = []
        for col in raw_cols:
            if col.strip():
                cols.append(replace_all_dot(col))
        if len(cols) < 14:
            continue

        try:
            variety_name = cols[0].strip()
            contract_id = cols[1].strip()
            if not contract_id:
                continue

            k = _build_kline_dict(
                date_str=date_str,
                exchange="dce",
                code=contract_id.upper(),
                open_price=cols[2],
                high_price=cols[3],
                low_price=cols[4],
                close_price=cols[5],
                pre_settle=cols[6],
                settle=cols[7],
                volume=cols[10],
                open_interest=cols[11],
                oi_change=cols[12],
                amount=cols[13],
            )

            # DCE有preClose(前结)和settle(结算价)，用settle做均价
            if k:
                k["前收"] = k.get("前收", 0)
                k["前均"] = k.get("前收", 0)  # 前均价约等于前结算价
                k["平均"] = _safe_float(cols[7])  # 结算价作为均价
                klines.append(k)

        except Exception as e:
            logger.debug(f"解析DCE行失败: {e}")
            continue

    return klines


def parse_kline_czce(date_str: str, filepath: str) -> List[Dict]:
    """
    解析郑商所(CZCE)日线数据

    格式 (特殊分隔，用|分隔):
    品种|合约|前结算|开盘|最高|最低|收盘|结算价|涨跌|涨跌率|成交量|持仓量|仓差|成交额|交割结算价
    不一定都用|分隔，也可能用特殊空格
    """
    klines = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        logger.error(f"读取CZCE文件失败: {filepath}, {e}")
        return klines

    # CZCE格式特殊：第一行为品种数量等信息，实际数据行从第二行开始
    lines = content.strip().split("\n")
    if len(lines) < 2:
        return klines

    # 跳过标题行（第0行），从第1行开始，按内容过滤表头和汇总行
    # 与 Java 的行为一致：跳过空行、包含"计"、包含"开"（表头）的行
    for i in range(1, len(lines)):
        line = lines[i].strip()
        if not line or "计" in line or "开" in line:
            continue

        # 预处理：去除所有空格和逗号（对应 Java ReplaceUtil.replaceAllSpaceAndDot）
        line = replace_all_space_and_dot(line)

        # 尝试多种分隔符
        cols = None
        for sep in ["|", "\t", ","]:
            parts = line.split(sep)
            if len(parts) >= 8:
                cols = parts
                break

        if not cols or len(cols) < 8:
            # 尝试固定宽度解析
            cols = _parse_fixed_width_czce(line)
            if not cols or len(cols) < 8:
                continue

        try:
            contract_id = cols[0].strip()
            if not contract_id or len(contract_id) < 3:
                continue

            # 标准化CZCE代码：3位数字 → 4位数字（如 AP610 → AP2610）
            normalized_code = normalize_czce_code(contract_id, date_str)

            # CZCE字段映射（可能变化）:
            # 0=合约, 1=前结算, 2=开盘, 3=最高, 4=最低, 5=收盘, 6=结算, 7=涨跌
            k = _build_kline_dict(
                date_str=date_str,
                exchange="czce",
                code=normalized_code,
                open_price=cols[2] if len(cols) > 2 else None,
                high_price=cols[3] if len(cols) > 3 else None,
                low_price=cols[4] if len(cols) > 4 else None,
                close_price=cols[5] if len(cols) > 5 else None,
                pre_settle=cols[1] if len(cols) > 1 else None,
                settle=cols[6] if len(cols) > 6 else None,
                volume=cols[9] if len(cols) > 9 else None,
                open_interest=cols[10] if len(cols) > 10 else None,
                oi_change=cols[11] if len(cols) > 11 else None,
                amount=cols[12] if len(cols) > 12 else None,
            )

            if k:
                k["平均"] = _safe_float(cols[6]) if len(cols) > 6 else 0
                klines.append(k)

        except Exception as e:
            logger.debug(f"解析CZCE行失败: {e}")
            continue

    return klines


def parse_kline_shfe_or_ine(exchange: str, date_str: str, filepath: str) -> List[Dict]:
    """
    解析上期所(SHFE)或能源中心(INE)日线数据

    格式 (JSON):
    {"o_curinstrument": [...], "o_curproduct": [...]}
    或
    {"data": [{"PRODUCTID": ..., "DELIVERYMONTH": ..., "OPENPRICE": ..., ...}, ...]}
    """
    klines = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        logger.error(f"读取{exchange}文件失败: {filepath}, {e}")
        return klines

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        logger.error(f"解析{exchange} JSON失败: {filepath}")
        return klines

    # 尝试多种JSON结构
    rows = None

    if isinstance(data, dict):
        # 结构1: {"data": [...]} (INE格式)
        if "data" in data and isinstance(data["data"], list):
            rows = data["data"]
        # 结构2: {"o_curinstrument": [...]} (SHFE格式)
        elif "o_curinstrument" in data and isinstance(data["o_curinstrument"], list):
            rows = data["o_curinstrument"]
        # 结构3: {"result": {"data": [...]}}
        elif "result" in data and isinstance(data["result"], dict):
            result = data["result"]
            if "data" in result and isinstance(result["data"], list):
                rows = result["data"]

    elif isinstance(data, list):
        rows = data

    if not rows:
        return klines

    for row in rows:
        if not isinstance(row, dict):
            continue

        try:
            # 获取品种代码和交割月份
            product_id_raw = (row.get("PRODUCTID") or row.get("PRODUCTSORTNO")
                              or row.get("productId") or row.get("variety", ""))
            delivery_month = (row.get("DELIVERYMONTH") or row.get("DELIVERYMONTH2")
                              or row.get("deliveryMonth", ""))

            if not product_id_raw or not delivery_month:
                continue

            # 去除 PRODUCTID 中的空格（对应 Java ReplaceUtil.replaceAllSpace）
            product_id = replace_all_space(str(product_id_raw))

            # 过滤汇总行和非期货品种：必须包含 "_f" 后缀（对应 Java: !prodcutId.contains("_f") → continue）
            if "_f" not in product_id:
                continue

            # 从 "_f" 前截取品种代码（对应 Java: prodcutId.split("_")[0]）
            product_code = product_id.split("_")[0]

            # SHFE 中排除 INE 品种（对应 Java: CommConstant.INE_PRODUCT_CODES.contains(productCode)）
            if exchange == "shfe" and product_code.upper() in INE_PRODUCT_CODES:
                continue

            # 构建完整合约代码（对应 Java: productCode + deliverMonth）
            code = product_code + delivery_month

            # 字段映射
            k = _build_kline_dict(
                date_str=date_str,
                exchange=exchange,
                code=code.upper(),
                open_price=row.get("OPENPRICE") or row.get("OPEN"),
                high_price=row.get("HIGHESTPRICE") or row.get("HIGH"),
                low_price=row.get("LOWESTPRICE") or row.get("LOW"),
                close_price=row.get("CLOSEPRICE") or row.get("CLOSE"),
                pre_settle=row.get("PRESETTLEMENTPRICE") or row.get("PRESETTLE"),
                settle=row.get("SETTLEMENTPRICE") or row.get("SETTLE"),
                volume=row.get("TURNOVER"),
                open_interest=row.get("OPENINTEREST") or row.get("OPENINTERESTVOL"),
                oi_change=row.get("OPENINTERESTCHG"),
                amount=row.get("TURNOVERVALUE") or row.get("TURNOVERMONEY"),
            )

            if k:
                k["平均"] = _safe_float(settle_val(row))
                klines.append(k)

        except Exception as e:
            logger.debug(f"解析{exchange}行失败: {e}")
            continue

    return klines


def parse_kline_cffex(date_str: str, filepath: str) -> List[Dict]:
    """
    解析中金所(CFFEX)日线数据

    格式 (CSV):
    合约代码,今开盘,最高价,最低价,成交量,成交金额,持仓量,持仓变化,今收盘,今结算,前结算,涨跌1,涨跌2,Delta
    （与Java KlineHisDataUtils.parseKlineDataOfCFFEX 完全对齐）
    """
    klines = []
    try:
        with open(filepath, "r", encoding="gb18030") as f:
            lines = f.readlines()
    except Exception:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as e:
            logger.error(f"读取CFFEX文件失败: {filepath}, {e}")
            return klines

    for line in lines:
        line = line.strip()
        # 跳过空行、表头行、汇总行（对应 Java: blank / 表头 / "计" / "开"）
        if not line or line.startswith("合约代码") or line.startswith("商品") or "计" in line or "开" in line:
            continue

        # 预处理：去除所有空格（对应 Java ReplaceUtil.replaceAllSpace）
        line = replace_all_space(line)

        cols = line.split(",")
        if len(cols) < 13:
            continue

        try:
            code = cols[0].strip()
            if not code or "小计" in code:
                continue

            # 过滤期权合约（包含 "-C-" 或 "-P-"）
            if "-C-" in code or "-P-" in code:
                continue

            # 期货合约模式校验（对应 Java CommConstant.FUTURE_PATTERN.matcher(codeStr).matches()）
            if not FUTURE_PATTERN.match(code):
                continue

            # CSV列映射（与Java一致）:
            # 0:合约代码, 1:今开盘, 2:最高价, 3:最低价, 4:成交量, 5:成交金额,
            # 6:持仓量, 7:持仓变化, 8:今收盘, 9:今结算, 10:前结算, 11:涨跌1, 12:涨跌2
            k = _build_kline_dict(
                date_str=date_str,
                exchange="cffex",
                code=code.upper(),
                open_price=cols[1],      # 今开盘
                high_price=cols[2],      # 最高价
                low_price=cols[3],       # 最低价
                close_price=cols[8],     # 今收盘
                pre_settle=cols[10],     # 前结算
                settle=cols[9],          # 今结算（均价参考）
                volume=cols[4],          # 成交量
                open_interest=cols[6],   # 持仓量
                oi_change=cols[7],       # 持仓变化
                amount=cols[5],          # 成交金额
            )

            if k:
                k["平均"] = _safe_float(cols[9])  # 今结算作为均价
                klines.append(k)

        except Exception as e:
            logger.debug(f"解析CFFEX行失败: {e}")
            continue

    return klines


def parse_kline_gfex(date_str: str, filepath: str) -> List[Dict]:
    """
    解析广期所(GFEX)日线数据（JSON格式）
    """
    klines = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        logger.error(f"读取GFEX文件失败: {filepath}, {e}")
        return klines

    rows = None
    if isinstance(data, dict):
        if "data" in data and isinstance(data["data"], list):
            rows = data["data"]
        elif "list" in data:
            rows = data["list"]

    if not rows:
        return klines

    for row in rows:
        if not isinstance(row, dict):
            continue
        try:
            # 过滤汇总行（variety 包含"计"）
            # 去除空格再检查（对应 Java ReplaceUtil.replaceAllSpace(varietyName)）
            variety_name = replace_all_space(str(row.get("variety", "")))
            if "计" in variety_name:
                continue

            # 合约代码 = 品种代码 + 交割月份（与Java一致: varietyOrder + delivMonth）
            # 去除空格再拼接（对应 Java ReplaceUtil.replaceAllSpace(varietyOrder)）
            product_code = replace_all_space(str(row.get("varietyOrder", "")))
            deliv_month = row.get("delivMonth", "")
            code = product_code + deliv_month
            if not code or not product_code:
                continue

            k = _build_kline_dict(
                date_str=date_str,
                exchange="gfex",
                code=code.upper(),
                open_price=row.get("open"),
                high_price=row.get("high"),
                low_price=row.get("low"),
                close_price=row.get("close"),
                pre_settle=row.get("lastClear"),
                settle=row.get("clearPrice"),
                volume=row.get("volumn"),
                open_interest=row.get("openInterest"),
                oi_change=row.get("diffI"),
                amount=row.get("turnover"),
            )

            if k:
                k["平均"] = _safe_float(settle_val(row))
                klines.append(k)

        except Exception as e:
            logger.debug(f"解析GFEX行失败: {e}")
            continue

    return klines


def parse_stock_kline(date_str: str, filepath: str) -> List[Dict]:
    """
    解析股票/指数K线数据

    格式 (CSV):
    日期,代码,类型,交易所,前收,开盘,最高,最低,收盘,平均,换手率,成交量,成交金额
    """
    klines = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except Exception as e:
        logger.error(f"读取股票K线文件失败: {filepath}, {e}")
        return klines

    for i in range(1, len(lines)):  # 跳过header
        line = lines[i].strip()
        if not line:
            continue

        cols = line.split(",")
        if len(cols) < 13:
            continue

        try:
            trade_date = cols[0].strip()
            code = cols[1].strip()
            exchange = cols[3].strip().lower()
            sec_type = cols[2].strip() if len(cols) > 2 else "s"

            k = {
                "日期": trade_date,
                "代码": code,
                "交易所": exchange,
                "前收": _safe_float(cols[4]),
                "前均": _safe_float(cols[4]),
                "开盘": _safe_float(cols[5]),
                "最高": _safe_float(cols[6]),
                "最低": _safe_float(cols[7]),
                "收盘": _safe_float(cols[8]),
                "平均": _safe_float(cols[9]),
                "换手率": _safe_float(cols[10]),
                "成交量": int(_safe_float(cols[11])),
                "成交金额": _safe_float(cols[12]),
                "持仓量": 0,
                "仓差": 0,
                "持仓市值": 0,
                "secType": sec_type,
                "period": "d",
            }

            # 计算派生字段（幅度保留6位小数，统一使用小数格式而非百分比）
            k["涨跌"] = round(k["收盘"] - k["前收"], 4)
            k["均价涨跌"] = round(k["平均"] - k["前均"], 4)
            k["涨跌幅度"] = round(k["涨跌"] / k["前收"], 6) if k["前收"] else 0
            k["均价涨跌幅度"] = round(k["均价涨跌"] / k["前均"], 6) if k["前均"] else 0
            k["振动价格"] = round(k["最高"] - k["最低"], 4)
            k["振动幅度"] = round(k["振动价格"] / k["开盘"], 6) if k["开盘"] else 0

            if k["换手率"] > 0:
                k["持仓量"] = round(k["成交量"] / k["换手率"], 2)
                k["持仓市值"] = round(k["成交金额"] / k["换手率"], 0)
            else:
                k["持仓量"] = k["成交量"]
                k["持仓市值"] = k["成交金额"]

            # //通过换手率与成交量反推流通股本与流通市值
			# if(k.getTurnoverRate() != null && k.getTurnoverRate().compareTo(BigDecimal.ZERO) > 0) {
			# 	k.setHoldingVolume(k.getTurnoverVolume().divide(k.getTurnoverRate(), 0, RoundingMode.HALF_UP));
			# 	k.setHoldingAmount(k.getTurnoverAmount().divide(k.getTurnoverRate(), 2, RoundingMode.HALF_UP));
			# } else {
			# 	k.setHoldingVolume(k.getTurnoverVolume());
			# 	k.setHoldingAmount(k.getTurnoverAmount());
			# }

            klines.append(k)

        except Exception as e:
            logger.debug(f"解析股票K线行失败: {e}")
            continue

    return klines


# ============================================================
# 解析器映射
# ============================================================

_PARSERS = {
    "dce": parse_kline_dce,
    "czce": parse_kline_czce,
    "shfe": lambda d, f: parse_kline_shfe_or_ine("shfe", d, f),
    "ine": lambda d, f: parse_kline_shfe_or_ine("ine", d, f),
    "cffex": parse_kline_cffex,
    "gfex": parse_kline_gfex,
    "bse": parse_stock_kline,
    "szse": parse_stock_kline,
    "sse": parse_stock_kline,
    "idx": parse_stock_kline,
}


# ============================================================
# 辅助函数
# ============================================================

def _safe_float(val) -> float:
    """安全解析浮点数"""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", "").replace(" ", "")
    if s == "" or s == "-" or s == "--":
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def _safe_int(val) -> int:
    """安全解析整数"""
    if val is None:
        return 0
    if isinstance(val, int):
        return val
    try:
        return int(float(str(val).strip().replace(",", "")))
    except (ValueError, TypeError):
        return 0


def settle_val(row: dict) -> float:
    """获取结算价"""
    for key in ["SETTLEMENTPRICE", "SETTLE", "settlePrice", "settle_price",
                "clearPrice"]:
        v = row.get(key)
        if v is not None:
            return v
    return 0.0


def _build_kline_dict(date_str: str, exchange: str, code: str,
                      open_price=None, high_price=None, low_price=None,
                      close_price=None, pre_settle=None, settle=None,
                      volume=None, open_interest=None, oi_change=None,
                      amount=None) -> Optional[Dict]:
    """构建统一的K线字典（对齐 Java KlineConvertUtils.generateFutureKline）"""
    # 对应 Java: if(open == null) { return; }
    # open 为空或零则跳过整条记录
    if is_blank_or_zero(open_price):
        return None

    open_v = _safe_float(open_price)

    # 对应 Java: 各字段为 null 时用 open 回退
    # String highest = isBlankOrZero(cols.get(5)) ? open : cols.get(5);
    high_v = open_v if is_blank_or_zero(high_price) else _safe_float(high_price)
    low_v = open_v if is_blank_or_zero(low_price) else _safe_float(low_price)
    close_v = open_v if is_blank_or_zero(close_price) else _safe_float(close_price)
    # average 对应结算价，Java 中也为 null 时回退到 open
    average_v = open_v if is_blank_or_zero(settle) else _safe_float(settle)

    pre_settle_v = _safe_float(pre_settle) if not is_blank_or_zero(pre_settle) else 0.0
    vol_v = _safe_int(volume)
    oi_v = _safe_int(open_interest)
    oi_c_v = _safe_int(oi_change) if not is_blank_or_zero(oi_change) else 0
    amt_v = _safe_float(amount)

    # 检查是否为期货指数合约（如 RB00）- 这些不需要
    if _is_future_index(code):
        return None

    # 过滤禁止交易的品种
    product = get_product_code(code)
    if is_forbidden_code(product):
        return None

    # 期货模板校验（对应 Java FutureUtils.getFutureTemplateByContractCode）
    # 仅期货交易所需要校验
    if exchange in ("dce", "czce", "shfe", "ine", "cffex", "gfex"):
        if not has_future_template(product):
            return None

    # 超远月交割过滤（对应 Java TradeDayUtil.isDeliveryMonthTooLong）
    delivery_year, delivery_month = get_delivery_info(code)
    if delivery_year and delivery_month:
        try:
            trade_date = datetime.strptime(date_str, "%Y%m%d")
            trade_year = trade_date.year
            trade_month = trade_date.month
            if is_delivery_month_too_long(trade_year, trade_month,
                                           delivery_year, delivery_month):
                return None
        except (ValueError, TypeError):
            pass

    # 均价：使用结算价（对应 Java average），若无法获取则用 open 回退
    # Java: String average = isBlankOrZero(cols.get(8)) ? open : cols.get(8);
    avg = average_v
    if avg <= 0:
        avg = open_v  # Java 中均价为0时回退到开盘价，而非(O+H+L+C)/4

    scale = get_price_scale(exchange, code)
    avg = round(avg, scale)

    # 从缓存获取上一交易日收盘价（用于前收）
    cached_close = get_last_close(exchange, code)
    if not cached_close or cached_close <= 0:
        cached_close = None

    # 前收回退逻辑（对齐 Java KlineCalculateUtils.updatePreCloseAndPreAverage）
    # Java:
    #   if(preClose == null || preClose == 0) {
    #     if(preAverage != null && preAverage > 0) preClose = preAverage;
    #     else preClose = open;
    #   }
    #   if(preAverage == null || preAverage == 0) preAverage = preClose;
    #
    # 即：preClose 优先用缓存收盘价，其次用前结算价，最后用开盘价
    # preAverage 优先用前结算价，其次用缓存收盘价，最后用 preClose
    pre_close_v = cached_close or pre_settle_v
    if pre_close_v <= 0:
        pre_close_v = open_v
    pre_avg_v = pre_settle_v if pre_settle_v > 0 else (cached_close or pre_close_v)

    k = {
        "日期": date_str,
        "代码": code,
        "交易所": exchange.lower(),
        "前收": round(pre_close_v, scale),
        "前均": round(pre_avg_v, scale),
        "开盘": round(open_v, scale),
        "最高": round(high_v, scale),
        "最低": round(low_v, scale),
        "收盘": round(close_v, scale),
        "平均": round(avg, scale),
        "涨跌": 0,
        "均价涨跌": 0,
        "换手率": 0.0,
        "成交量": vol_v,
        "持仓量": oi_v,
        "仓差": oi_c_v,
        "成交金额": amt_v,
        "持仓市值": 0,
        "涨跌幅度": 0.0,
        "均价涨跌幅度": 0.0,
        "振动价格": 0.0,
        "振动幅度": 0.0,
        "secType": "f",
        "period": "d",
    }

    # 计算涨跌
    # 涨跌 = 收盘 - 前收（基于上一交易日收盘价）
    # 均价涨跌 = 平均(结算价) - 前均（基于前结算价）
    if pre_close_v > 0:
        k["涨跌"] = round(k["收盘"] - k["前收"], scale)
        k["涨跌幅度"] = round(k["涨跌"] / pre_close_v, 6)
    if pre_avg_v > 0:
        k["均价涨跌"] = round(k["平均"] - k["前均"], scale)
        k["均价涨跌幅度"] = round(k["均价涨跌"] / pre_avg_v, 6)

    # 振动 = 最高 - 最低；振动幅度 = 振动 / 开盘价
    # Java: vibrateRate = vibrateValue / open （对齐 KlineCalculateUtils.calculateAndUpdateVibrateValue）
    k["振动价格"] = round(k["最高"] - k["最低"], scale)
    if open_v > 0:
        k["振动幅度"] = round(k["振动价格"] / open_v, 6)

    # 换手率（对齐 Java KlineCalculateUtils.calculateTurnoverRate）
    # Java: if(holdingChange >= 0) holding = holdingVolume;
    #        else holding = holdingVolume - holdingChange;  // 负仓差时回退到前日持仓
    #        turnoverRate = turnoverVolume / holding;
    if vol_v > 0 and oi_v > 0:
        if oi_c_v >= 0:
            holding = oi_v
        else:
            holding = oi_v - oi_c_v  # 负仓差 → 前日持仓量 = 当前持仓 - 仓差
        if holding > 0:
            k["换手率"] = round(vol_v / holding, 6)
        else:
            k["换手率"] = 0.0
    else:
        k["换手率"] = 0.0

    # 交易单位（用于成交金额/持仓市值换算）
    unit = get_trade_unit(code)

    # 成交金额 = 成交量 * 均价 * 交易单位（自主计算，不依赖原始数据，保证换算一致性）
    if vol_v > 0 and avg > 0:
        k["成交金额"] = round(vol_v * avg * unit, 2)
    else:
        k["成交金额"] = amt_v

    # 持仓市值 = 持仓量 * 均价 * 交易单位
    k["持仓市值"] = round(oi_v * k["平均"] * unit, 2)

    # 将收盘价添加到缓存（对应 Java LastKlineUtil.addLastDayKLineToCache）
    add_last_close_to_cache(exchange, code, k["收盘"])

    return k


def _is_future_index(code: str) -> bool:
    """判断是否为期货指数合约（以00结尾）

    仅对期货合约代码（数字部分<=4位，如jm00、rb00）生效，
    排除6位数字的股票代码（如600000）。
    """
    nums = re.findall(r"\d+", code)
    if nums:
        num = nums[0]
        # 期货合约数字部分为2-4位，股票代码为6位
        return len(num) <= 4 and num.endswith("00")
    return False


def _parse_fixed_width_czce(line: str) -> Optional[List[str]]:
    """尝试固定宽度解析CZCE格式"""
    # CZCE可能使用空格分隔的固定宽度格式
    parts = line.split()
    if len(parts) >= 8 and re.match(r"[A-Za-z]+\d+", parts[0]):
        return parts
    return None


# ============================================================
# 主转换逻辑
# ============================================================

def parse_and_generate_klines(exchange: str, year: int = None) -> Dict[str, int]:
    """
    解析原始下载数据并生成标准化K线CSV文件

    流程：
    1. 扫描 original/new/d/{exchange}/ 下的所有txt文件
    2. 按交易所规则解析原始数据
    3. 合并为统一的K线记录
    4. 按代码分组，写入 {DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv

    Args:
        exchange: 交易所代码
        year: 可选，只处理指定年份

    Returns:
        {"klines": K线条数, "files": 写入文件数}
    """
    if exchange not in _PARSERS:
        logger.error(f"不支持的交易所: {exchange}")
        return {"klines": 0, "files": 0}

    # 清除最后K线缓存（确保每次转换时重新加载最新数据）
    clear_last_kline_cache()

    base_dir = get_download_base_dir(exchange)
    if not os.path.isdir(base_dir):
        os.makedirs(base_dir, exist_ok=True)
        logger.info(f"自动创建下载目录: {base_dir}")
        return {"klines": 0, "files": 0}

    # 获取最后更新日期
    from src.core.data.local_data.data_date_mgr import get_exchange_last_date
    last_update_date = get_exchange_last_date(exchange, "d")
    if year and last_update_date:
        # 跳过已处理的年份
        if int(last_update_date[:4]) > year:
            return {"klines": 0, "files": 0}

    logger.info(f"准备从 {base_dir} 解析 {exchange} K线数据")

    all_klines: List[Dict] = []
    total_files = 0
    processed_files = 0

    # 递归扫描所有txt文件
    for root, dirs, files in os.walk(base_dir):
        # 按年份过滤
        if year:
            dirs[:] = [d for d in dirs if d == str(year)]

        for f in sorted(files):
            if not f.endswith(".txt"):
                continue

            filepath = os.path.join(root, f)

            # 解析文件名中的日期
            try:
                parts = f.replace(".txt", "").split("_")
                if len(parts) < 3:
                    continue
                date_str = parts[-1]
                if len(date_str) != 8 or not date_str.isdigit():
                    continue
            except Exception:
                continue

            total_files += 1

            # 检查是否已处理过
            if last_update_date and date_str <= last_update_date:
                continue

            # 调用对应解析器
            parser = _PARSERS[exchange]
            try:
                klines = parser(date_str, filepath)
                if klines:
                    all_klines.extend(klines)
                    processed_files += 1
                    if processed_files % 50 == 0:
                        logger.debug(f"{exchange}: 已处理 {processed_files} 个文件, "
                                     f"累计 {len(all_klines)} 条记录")
            except Exception as e:
                logger.error(f"解析文件失败: {filepath}, {e}")

    logger.info(f"{exchange}: 共扫描 {total_files} 个文件, "
                f"新处理 {processed_files} 个, 累计 {len(all_klines)} 条K线")

    if not all_klines:
        logger.info(f"{exchange}: 无新数据需要处理")
        return {"klines": 0, "files": 0}

    # 按代码分组并写入文件
    written_count = _write_klines_by_code(exchange, all_klines)

    # 生成最后交易日数据
    _generate_last_day_data(exchange)

    # 更新最后处理日期
    if all_klines:
        dates = sorted(set(k["日期"] for k in all_klines))
        if dates:
            from src.core.data.local_data.data_date_mgr import set_exchange_last_date
            set_exchange_last_date(exchange, dates[-1])

    logger.info(f"{exchange}: K线数据转换完成")
    return {"klines": len(all_klines), "files": written_count}


def _write_klines_by_code(exchange: str, klines: List[Dict]) -> int:
    """按代码分组写入CSV文件

    期货按月份代码分组（同月不同年份的合约合并到同一文件），
    股票/指数按完整代码分组。

    Returns:
        写入的文件数
    """
    is_future_exchange = exchange.lower() in ("dce", "czce", "shfe",
                                                "ine", "cffex", "gfex")

    code_groups: Dict[str, List[Dict]] = defaultdict(list)
    for k in klines:
        if is_future_exchange:
            group_key = to_month_code(k["代码"])
        else:
            group_key = k["代码"]
        code_groups[group_key].append(k)

    # 确定是否需要对非CZCE/CFFEX的期货交易所做大小写统一
    # DCE/SHFE/INE/GFEX 的 sub_dir 和文件名应使用小写
    _lowercase_exchanges = {"dce", "shfe", "ine", "gfex"}
    need_lower = exchange.lower() in _lowercase_exchanges

    # 准备写入任务列表
    write_tasks = []
    for group_key, group_klines in code_groups.items():
        sub_dir = get_sub_dir(group_key, exchange)
        if is_future_exchange:
            symbol = group_key.lower() if need_lower else group_key
        else:
            symbol = group_key
        filepath = get_code_data_filepath(exchange, sub_dir, symbol)
        write_tasks.append((filepath, group_klines))

    # 并行写入各品种文件（IO密集任务）
    written_count = 0
    with ThreadPoolExecutor(max_workers=min(8, len(write_tasks))) as executor:
        futures = {
            executor.submit(_write_single_code_file, filepath, klines): filepath
            for filepath, klines in write_tasks
        }
        for future in as_completed(futures):
            try:
                if future.result():
                    written_count += 1
            except Exception as e:
                logger.error(f"写入文件失败: {futures[future]}, {e}")

    logger.info(f"{exchange}: 写入 {written_count} 个品种文件")
    return written_count


def _write_single_code_file(filepath: str, group_klines: List[Dict]) -> bool:
    """写入单个品种的K线CSV文件（线程安全，用于并行写入）

    会读取已有数据合并去重。
    """
    _ensure_dir(filepath)

    new_df = pd.DataFrame(group_klines)
    for col in KLINE_CSV_HEADER:
        if col not in new_df.columns:
            new_df[col] = 0
    new_df = new_df[KLINE_CSV_HEADER]
    new_df["日期"] = new_df["日期"].astype(str)

    # 合并已有数据
    if os.path.exists(filepath):
        try:
            existing = pd.read_csv(filepath, encoding="utf-8", dtype={"日期": str})
            if set(KLINE_CSV_HEADER).issubset(set(existing.columns)):
                existing = existing[KLINE_CSV_HEADER]
                existing["日期"] = existing["日期"].astype(str)
                combined = pd.concat([existing, new_df], ignore_index=True)
            else:
                combined = new_df
        except Exception:
            combined = new_df
    else:
        combined = new_df

    if "日期" in combined.columns:
        combined = combined.drop_duplicates(subset=["日期"], keep="last")
        combined = combined.sort_values("日期")

    combined.to_csv(filepath, index=False, encoding="utf-8")
    return True


def _generate_last_day_data(exchange: str) -> None:
    """
    生成最后交易日K线汇总文件

    扫描 code/d/{exchange}/ 下的所有CSV文件，
    提取每个品种的最后一条记录，写入 last/lk_{exchange}_d.csv
    """
    last_records = []
    base_code_dir = os.path.join(settings.DATA_ROOT, "code", "d", exchange.lower())

    if not os.path.isdir(base_code_dir):
        return

    for root, dirs, files in os.walk(base_code_dir):
        for f in files:
            if not f.endswith("_d.csv"):
                continue
            filepath = os.path.join(root, f)
            try:
                df = pd.read_csv(filepath, encoding="utf-8", dtype={"日期": str})
                if not df.empty:
                    last_row = df.iloc[-1:].copy()
                    last_records.append(last_row)
            except Exception as e:
                logger.debug(f"读取 {filepath} 失败: {e}")

    if not last_records:
        return

    combined = pd.concat(last_records, ignore_index=True)
    if "日期" in combined.columns:
        combined = combined.sort_values("日期")

    last_filepath = get_last_data_filepath(exchange)
    _ensure_dir(last_filepath)
    combined.to_csv(last_filepath, index=False, encoding="utf-8")
    logger.info(f"{exchange}: 最后交易日数据已更新, {len(combined)} 条")


def _ensure_dir(filepath: str):
    """确保目录存在"""
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)


# ============================================================
# 公开API — 按交易所分组 + 全量
# ============================================================

# 交易所分组
FUTURE_EXCHANGES = ["dce", "czce", "shfe", "ine", "cffex", "gfex"]
STOCK_EXCHANGES = ["sse", "szse", "bse"]
INDEX_EXCHANGES = ["idx"]


def parse_and_generate_future_klines():
    """解析并生成所有期货交易所的K线数据"""
    total_start = time.time()
    logger.info("开始转换期货K线数据...")
    stats: Dict[str, Dict] = {}
    for ex in FUTURE_EXCHANGES:
        ex_start = time.time()
        logger.info(f"处理 {ex} K线数据...")
        try:
            result = parse_and_generate_klines(ex)
            ex_elapsed = time.time() - ex_start
            stats[ex] = {
                "klines": result.get("klines", 0) if result else 0,
                "files": result.get("files", 0) if result else 0,
                "elapsed": ex_elapsed,
            }
        except Exception as e:
            logger.error(f"处理 {ex} 失败: {e}")
            stats[ex] = {"klines": 0, "files": 0, "elapsed": time.time() - ex_start}

    total_elapsed = time.time() - total_start
    total_klines = sum(s["klines"] for s in stats.values())
    total_files = sum(s["files"] for s in stats.values())
    logger.info(
        f"期货K线转换汇总: 总K线={total_klines}条, 总写入文件={total_files}个, "
        f"总耗时={total_elapsed:.1f}秒"
    )
    for ex in FUTURE_EXCHANGES:
        if ex in stats:
            s = stats[ex]
            logger.info(
                f"  {ex:6s}: K线={s['klines']}条, 文件={s['files']}个, "
                f"耗时={s['elapsed']:.1f}秒"
            )


def parse_and_generate_stock_klines():
    """解析并生成所有股票交易所的K线数据"""
    logger.info("开始转换股票K线数据...")
    for ex in STOCK_EXCHANGES:
        logger.info(f"处理 {ex} K线数据...")
        try:
            parse_and_generate_klines(ex)
        except Exception as e:
            logger.error(f"处理 {ex} 失败: {e}")
    logger.info("股票K线数据转换完成")


def parse_and_generate_index_klines():
    """解析并生成指数K线数据"""
    logger.info("开始转换指数K线数据...")
    for ex in INDEX_EXCHANGES:
        logger.info(f"处理 {ex} K线数据...")
        try:
            parse_and_generate_klines(ex)
        except Exception as e:
            logger.error(f"处理 {ex} 失败: {e}")
    logger.info("指数K线数据转换完成")


def parse_and_generate_all():
    """解析并生成所有交易所的K线数据"""
    exchanges = FUTURE_EXCHANGES + STOCK_EXCHANGES + INDEX_EXCHANGES
    for ex in exchanges:
        logger.info(f"处理 {ex} K线数据...")
        try:
            parse_and_generate_klines(ex)
        except Exception as e:
            logger.error(f"处理 {ex} 失败: {e}")


if __name__ == "__main__":
    parse_and_generate_all()
