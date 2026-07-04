# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: tools/agiquant-data/agiquant_data/symbol_utils.py

"""
品种代码标准化 & CSV 路径映射 — 不依赖 agiquant src，完全独立。

支持的功能：
- 解析规范化品种代码 (rb00.SHFE → {exchange, code, sub_dir})
- CSV 文件路径映射
- 期货品种代码标准化（裸代码→主力合约+交易所）
- 日期格式解析
- 从本地 CSV 加载 K 线数据
"""

import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

import pandas as pd

# ==================== 常量映射 ====================

# 交易所后缀 → 目录名
EXCHANGE_DIR_MAP: Dict[str, str] = {
    "SSE": "sse", "SH": "sse",
    "SZSE": "szse", "SZ": "szse",
    "BSE": "bse", "BJ": "bse",
    "SHFE": "shfe", "DCE": "dce", "CZCE": "czce",
    "CFFEX": "cffex", "INE": "ine", "GFEX": "gfex",
    "IDX": "idx",
}

# CZCE/CFFEX 子目录用大写，其余用小写
UPPER_CASE_EXCHANGES = {"CZCE", "CFFEX"}

# K 线周期 → 文件后缀
FREQ_SUFFIX_MAP: Dict[str, str] = {"1d": "d", "1w": "w", "1M": "m"}

# 日线及以上周期集合
DAILY_AND_ABOVE = {"1d", "1w", "1M", "3M", "6M", "1Y"}

# CSV 中文列名 → 英文列名
COLUMN_RENAME_MAP: Dict[str, str] = {
    "日期": "datetime",
    "开盘": "open",
    "最高": "high",
    "最低": "low",
    "收盘": "close",
    "成交量": "volume",
    "成交金额": "amount",
    "持仓量": "open_interest",
    "换手率": "turnover_rate",
    "持仓市值": "holding_amount",
    "涨跌": "change_value",
    "涨跌幅度": "change_rate",
}

# 核心 OHLCV 字段
OHLCV_COLUMNS = ["open", "high", "low", "close", "volume"]


# ==================== 品种代码解析 ====================

def parse_symbol(symbol: str) -> dict:
    """解析规范化品种代码（含交易所后缀）为结构化字段。

    Args:
        symbol: 如 'rb00.SHFE', '600000.SSE', 'zs_000001.IDX'

    Returns:
        {
            'code': 'rb00',           # 品种代码（含数字后缀）
            'base_code': 'rb',        # 去除数字后的纯品种代码
            'exchange': 'SHFE',       # 交易所后缀（大写）
            'exchange_dir': 'shfe',   # 目录名（小写）
            'sub_dir': 'rb',          # 子目录名（CZCE/CFFEX大写，其余小写）
        }
    """
    if "." not in symbol:
        raise ValueError(f"品种代码缺少交易所后缀: {symbol}")

    code, exchange_suffix = symbol.split(".", 1)
    exchange_suffix = exchange_suffix.upper()
    exchange_dir = EXCHANGE_DIR_MAP.get(exchange_suffix, exchange_suffix.lower())
    base_code = re.sub(r"\d+$", "", code)

    # 确定子目录
    if exchange_suffix == "IDX":
        sub_dir = code[:4]  # zs_0, zs_3 等
    elif exchange_suffix in ("SSE", "SH", "SZSE", "SZ", "BSE", "BJ"):
        sub_dir = code[:3]  # 600, 000, 159 等
    elif exchange_suffix in UPPER_CASE_EXCHANGES:
        sub_dir = base_code.upper()
    else:
        sub_dir = base_code.lower()

    return {
        "code": code,
        "base_code": base_code,
        "exchange": exchange_suffix,
        "exchange_dir": exchange_dir,
        "sub_dir": sub_dir,
    }


# ==================== CSV 路径映射 ====================

def get_csv_path(data_root: str, symbol: str, frequency: str = "1d") -> Optional[Path]:
    """获取品种 K 线 CSV 文件路径。

    回退逻辑：jm2609 → jm09（4 位年份 → 2 位月份）
    因为本地文件统一用 2 位月份编号命名。
    """
    freq = FREQ_SUFFIX_MAP.get(frequency, "d")
    info = parse_symbol(symbol)
    root = Path(data_root)

    path = (
        root / "code" / freq / info["exchange_dir"] / info["sub_dir"]
        / f"{info['code']}_{freq}.csv"
    )
    if path.exists():
        return path

    # 合约回退: jm2609 → jm09（保留月份部分）
    # rb2610 → 提取 rb + (年)26(月)10 → rb10
    if re.match(r"^[a-zA-Z]+\d{4}$", info["code"]):
        fallback_code = re.sub(r"^([a-zA-Z]+)\d{2}(\d{2})$", r"\1\2", info["code"])
        fallback_path = (
            root / "code" / freq / info["exchange_dir"] / info["sub_dir"]
            / f"{fallback_code}_{freq}.csv"
        )
        if fallback_path.exists():
            return fallback_path

    return None


# ==================== CSV 数据加载 ====================

def load_csv(
    data_root: str,
    symbol: str,
    frequency: str = "1d",
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> pd.DataFrame:
    """从本地 CSV 加载 K 线数据，返回标准 OHLCV DataFrame。

    Args:
        data_root: 数据根目录（含 code/ 子目录）
        symbol: 规范化品种代码，如 'rb00.SHFE'
        frequency: K 线周期
        start: 开始日期
        end: 结束日期

    Returns:
        pd.DataFrame，DatetimeIndex，含 open/high/low/close/volume 等字段。
        无数据时返回空 DataFrame。
    """
    path = get_csv_path(data_root, symbol, frequency)
    if path is None:
        return pd.DataFrame()

    df = pd.read_csv(path, encoding="utf-8")
    if df.empty:
        return df

    # 重命名列
    df.rename(columns=COLUMN_RENAME_MAP, inplace=True)

    # 转换日期索引
    if "datetime" in df.columns:
        df["datetime"] = pd.to_datetime(df["datetime"], format="%Y%m%d")
        df.set_index("datetime", inplace=True)
        df.index.name = "datetime"

    # 日期过滤
    if start:
        start_dt = _to_timestamp(parse_date(start))
        df = df[df.index >= start_dt]
    if end:
        end_dt = _to_timestamp(parse_date(end))
        df = df[df.index <= end_dt]

    return df


# ==================== 日期解析 ====================

_DATE_FORMATS = [
    "%Y%m%d", "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d",
    "%Y%m%d%H%M%S", "%Y%m%d%H%M", "%Y%m%d%H",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
    "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M",
]


def parse_date(date_str: str) -> str:
    """解析多种日期格式，返回 yyyyMMdd 字符串。

    Args:
        date_str: 如 '2026-01-01', '20260101', '2026/01/01'

    Returns:
        '20260101'
    """
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y%m%d")
        except ValueError:
            continue
    try:
        return pd.to_datetime(date_str).strftime("%Y%m%d")
    except Exception:
        pass
    return date_str


def _to_timestamp(date_yyyymmdd: str):
    """将 yyyyMMdd 字符串转为 pandas Timestamp（兼容时区感知索引）。"""
    return pd.to_datetime(date_yyyymmdd, format="%Y%m%d")


# ==================== 品种代码标准化 ====================

def guess_exchange(symbol: str) -> str:
    """根据规则智能补全交易所后缀。

    规则:
        zs_ 开头 → .IDX (指数)
        6 位纯数字 → 按前 3 位判断:
            000/001/002/003/300/301 → .SZ (深交所)
            600/601/603/605/605/688/689 → .SH (上交所)
            920 → .BJ (北交所)
            其他 → .SZ (默认深交所)
        期货代码 → 不添加后缀，交给 Python 处理

    Args:
        symbol: 可能不含交易所后缀的品种代码

    Returns:
        补全后缀后的代码，或原样返回
    """
    if symbol.startswith("zs_"):
        return symbol + ".IDX"

    if re.match(r"^\d{6}$", symbol):
        prefix = symbol[:3]
        if prefix in ("000", "001", "002", "003", "300", "301"):
            return symbol + ".SZ"
        if prefix in ("600", "601", "603", "605", "688", "689"):
            return symbol + ".SH"
        if prefix == "920":
            return symbol + ".BJ"
        return symbol + ".SZ"

    return symbol


def normalize_kline_symbol(symbol: str, data_root: str) -> str:
    """将用户输入的品种代码标准化为「含交易所后缀」的规范格式。

    处理规则：
        - 已有后缀 (含 .) → 直接返回
        - 6 位纯数字 → guess_exchange 补全
        - zs_ 开头 → 补 .IDX
        - 字母+4 位数字 (如 jm2609) → 查 exchange + 补后缀
        - 字母+00 (如 jm00) → 查 exchange + 补后缀
        - 字母+2 位数字 (如 jm09) → 查 exchange + 补后缀
        - 纯字母 (如 jm) → 查 exchange + 主力合约

    Args:
        symbol: 用户输入的品种代码
        data_root: 数据根目录

    Returns:
        规范化品种代码
    """
    if "." in symbol:
        return symbol

    # 6 位股票代码
    if re.match(r"^\d{6}$", symbol):
        return guess_exchange(symbol)

    # 指数代码
    if symbol.startswith("zs_"):
        return symbol + ".IDX"

    # 期货代码: 解析为 基代码 + 数字后缀
    m = re.match(r"^([a-zA-Z]+)(\d*)$", symbol)
    if m is None:
        return symbol

    base = m.group(1)
    suffix = m.group(2)

    # 查交易所
    exchange = _get_futures_exchange(base, data_root)
    if exchange is None:
        return symbol

    if suffix == "00":
        # 加权指数
        return f"{base}00.{exchange}"

    if re.match(r"^\d{4}$", suffix):
        # 4 位年月，如 2609
        return f"{base}{suffix}.{exchange}"

    if re.match(r"^\d{2}$", suffix):
        # 2 位月份，如 09
        return f"{base}{suffix}.{exchange}"

    # 裸品种代码 → 查主力合约
    contract = _get_main_future_contract(base, exchange, data_root)
    if contract:
        return f"{contract}.{exchange}"

    # 回退
    return f"{base}.{exchange}"


def resolve_symbol_type(symbol: str) -> str:
    """判断品种类型: 'futures' | 'stock' | 'fund' | 'index' | 'unknown'

    Args:
        symbol: 规范化品种代码（含交易所后缀）

    Returns:
        类型字符串
    """
    if "." not in symbol:
        return "unknown"

    _, exchange = symbol.split(".", 1)
    exchange = exchange.upper()

    if exchange in UPPER_CASE_EXCHANGES or exchange in ("SHFE", "DCE", "INE", "GFEX"):
        return "futures"
    if exchange == "IDX":
        return "index"
    if exchange in ("SSE", "SH", "SZSE", "SZ", "BSE", "BJ"):
        # 可能是 stock 或 fund，暂按 stock 处理
        return "stock"

    return "unknown"


def resolve_symbol_name(symbol: str, data_root: str) -> str:
    """根据品种代码返回中文名称（从配置 CSV 查询）。

    Args:
        symbol: 规范化品种代码
        data_root: 数据根目录

    Returns:
        品种中文名称，查不到返回空字符串
    """
    if "." not in symbol:
        return ""

    code, exchange = symbol.split(".", 1)
    exchange = exchange.upper()
    # 期货: 去除数字后缀，只取品种基码
    base_code = re.sub(r"\d+$", "", code) if exchange not in ("SSE", "SH", "SZSE", "SZ", "BSE", "BJ", "IDX") else code

    root = Path(data_root)
    type_ = resolve_symbol_type(symbol)

    try:
        if type_ == "futures":
            csv_path = root / "base" / "future_config.csv"
            key_col = "品种代码"
            name_col = "品种名称"
            code = base_code  # 用基码查询
        elif type_ in ("stock", "fund"):
            # 股票和基金都在 stock_codes.csv 中
            csv_path = root / "base" / "stock_codes.csv"
            key_col = "证券代码"
            name_col = "证券名称"
        elif type_ == "index":
            csv_path = root / "base" / "zscodes.csv"
            key_col = "股指代码"
            name_col = "股指名称"
        else:
            return ""

        if not csv_path.exists():
            return ""

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                val = row.get(key_col, "")
                # 期货品种代码不区分大小写
                if type_ == "futures":
                    if val.upper() == code.upper():
                        return row.get(name_col, "")
                elif val == code:
                    return row.get(name_col, "")

    except Exception:
        pass

    return ""


# ==================== 内部辅助 ====================

def _get_futures_exchange(base_code: str, data_root: str) -> Optional[str]:
    """从 future_config.csv 查询期货品种所属交易所。

    Returns:
        'SHFE' / 'DCE' / 'CZCE' / 'CFFEX' / 'INE' / 'GFEX'，查不到返回 None
    """
    config_path = Path(data_root) / "base" / "future_config.csv"
    if not config_path.exists():
        return None

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("品种代码", "").upper() == base_code.upper():
                    return row.get("交易所代码", "").upper()
    except Exception:
        pass

    return None


def _get_main_future_contract(
    base_code: str, exchange: str, data_root: str
) -> Optional[str]:
    """从 main_future_{exchange}.json 获取当前主力合约。

    优先使用 {exchange_dir}_last 键，其次使用最新月份条目。

    Args:
        base_code: 品种代码（小写），如 'jm'
        exchange: 交易所代码（大写），如 'DCE'
        data_root: 数据根目录

    Returns:
        主力合约代码，如 'jm2609'；查不到返回 None
    """
    exchange_dir = EXCHANGE_DIR_MAP.get(exchange, exchange.lower())
    json_path = Path(data_root) / "main" / f"main_future_{exchange_dir}.json"
    if not json_path.exists():
        return None

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        last_key = f"{exchange_dir}_last"
        if last_key in data and base_code in data[last_key]:
            return data[last_key][base_code]

        # 取最新月份条目
        prefix = f"{exchange_dir}_"
        monthly_keys = sorted(
            [k for k in data.keys() if k.startswith(prefix) and len(k) > len(prefix)]
        )
        if monthly_keys:
            return data[monthly_keys[-1]].get(base_code)
    except Exception:
        pass

    return None


# ==================== 频率处理 ====================

def is_daily_or_above(frequency: str) -> bool:
    """判断是否为日线及以上周期。"""
    return frequency in DAILY_AND_ABOVE


def normalize_close_time(df: pd.DataFrame, frequency: str) -> pd.DataFrame:
    """日线及以上周期：将索引时间归一化到 15:15:00。

    兼容时区感知和时区无关的 DatetimeIndex。
    """
    if df.empty or frequency not in DAILY_AND_ABOVE:
        return df

    out = df.copy()
    try:
        if hasattr(out.index, "tz") and out.index.tz is not None:
            out.index = out.index.tz_convert(None)
        out.index = out.index.normalize() + pd.Timedelta(hours=15, minutes=15)
    except Exception:
        pass

    return out


# ==================== 回退频率 ====================

def resample_daily_to_higher(df: pd.DataFrame, frequency: str) -> pd.DataFrame:
    """将日线数据重采样到周线/月线/季线/年线。

    Args:
        df: 日线 DataFrame
        frequency: 目标频率

    Returns:
        重采样后的 DataFrame
    """
    if df.empty:
        return df

    freq_map = {"1w": "W", "1M": "ME", "3M": "QE", "6M": "6ME", "1Y": "YE"}
    rule = freq_map.get(frequency)
    if rule is None:
        return df

    ohlc = df[["open", "high", "low", "close", "volume"]].copy()

    resampled = ohlc.resample(rule).agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    })

    return resampled.dropna()
