#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/kline_convert.py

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

# 交易单位映射 (每手数量)
TRADE_UNITS = {
    "a": 10, "b": 10, "bb": 500, "c": 10, "cs": 10,
    "eb": 5, "eg": 10, "fb": 10, "i": 100, "j": 100,
    "jd": 10, "jm": 60, "l": 5, "lh": 16, "m": 10,
    "p": 10, "pg": 20, "pp": 5, "rr": 10, "y": 10,
    "CF": 5, "CJ": 5, "CY": 5, "FG": 20, "JR": 20,
    "LR": 20, "MA": 10, "OI": 10, "PF": 5, "PK": 5,
    "PM": 50, "PX": 5, "RI": 20, "RM": 10, "RS": 10,
    "SA": 20, "SF": 5, "SH": 20, "SM": 5, "SR": 10,
    "TA": 5, "UR": 20, "WH": 20, "ZC": 100,
    "cu": 5, "al": 5, "zn": 5, "pb": 5, "ni": 1,
    "sn": 1, "au": 1000, "ag": 15, "rb": 10, "wr": 10,
    "hc": 10, "ss": 5, "bu": 10, "ru": 10, "sp": 10,
    "fu": 10, "ao": 20, "br": 5,
    "sc": 1000, "lu": 10, "nr": 10, "bc": 5, "ec": 1,
    "IC": 200, "IF": 300, "IH": 300, "IM": 200,
    "T": 10000, "TF": 10000, "TL": 10000, "TS": 20000,
    "lc": 1, "si": 5,
}


# ============================================================
# 路径工具
# ============================================================

def get_download_base_dir(exchange: str) -> str:
    """原始数据下载根目录"""
    return os.path.join(ORIGINAL_DATA_ROOT, "new", "d", exchange.lower())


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
    """交易所级别最后转换日期记录文件"""
    return os.path.join(settings.DATA_ROOT, "last", "last_date_klines.json")


def get_last_download_klines_file() -> str:
    """品种级别最后下载日期记录文件"""
    return os.path.join(settings.DATA_ROOT, "last", "last_download_klines.json")


# ============================================================
# 品种识别工具
# ============================================================

def get_sub_dir(code: str, exchange: str) -> str:
    """获取子目录名"""
    exchange = exchange.lower()
    if exchange == "idx":
        return code[:4]
    elif exchange in ("sse", "szse", "bse"):
        return code[:3]
    else:
        # 期货：取品种代码（去数字）
        product = re.sub(r"\d+", "", code)
        return product.lower()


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
    """获取交易单位（每手数量）"""
    product = get_product_code(code)
    return TRADE_UNITS.get(product, 1)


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
        if not line:
            continue

        cols = line.split("\t")
        if len(cols) < 14:
            continue

        try:
            variety_name = cols[0].strip()
            # 跳过汇总行
            if "计" in variety_name or "均价" in variety_name:
                continue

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

    # 跳过前3行（品种统计信息）
    for i in range(3, len(lines)):
        line = lines[i].strip()
        if not line:
            continue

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

            # CZCE字段映射（可能变化）:
            # 0=合约, 1=前结算, 2=开盘, 3=最高, 4=最低, 5=收盘, 6=结算, 7=涨跌
            k = _build_kline_dict(
                date_str=date_str,
                exchange="czce",
                code=contract_id.upper(),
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
            product_id = (row.get("PRODUCTID") or row.get("PRODUCTSORTNO")
                          or row.get("productId") or row.get("variety", ""))
            delivery_month = (row.get("DELIVERYMONTH") or row.get("DELIVERYMONTH2")
                              or row.get("deliveryMonth", ""))

            if not product_id:
                continue

            # 构建完整合约代码
            if delivery_month:
                code = f"{product_id}{delivery_month}"
            else:
                code = str(product_id)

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
    合约代码,今开盘,最高价,最低价,今收盘,前结算价,涨跌1,涨跌2,成交量,持仓量,成交金额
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
        if not line or line.startswith("合约代码") or line.startswith("商品"):
            continue

        cols = line.split(",")
        if len(cols) < 11:
            continue

        try:
            code = cols[0].strip()
            if not code:
                continue

            k = _build_kline_dict(
                date_str=date_str,
                exchange="cffex",
                code=code.upper(),
                open_price=cols[1],
                high_price=cols[2],
                low_price=cols[3],
                close_price=cols[4],
                pre_settle=cols[5],
                settle=cols[5],  # CFFEX用前结算做参考
                volume=cols[8],
                open_interest=cols[9],
                oi_change=None,
                amount=cols[10],
            )

            if k:
                k["平均"] = _safe_float(cols[4])  # 近似用收盘价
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
            code = row.get("varietyCode") or row.get("contractCode", "")
            if not code:
                continue

            k = _build_kline_dict(
                date_str=date_str,
                exchange="gfex",
                code=code.upper(),
                open_price=row.get("openPrice"),
                high_price=row.get("highPrice"),
                low_price=row.get("lowPrice"),
                close_price=row.get("closePrice"),
                pre_settle=row.get("preSettlePrice"),
                settle=row.get("settlePrice"),
                volume=row.get("volume"),
                open_interest=row.get("openInterest"),
                oi_change=row.get("oiChange"),
                amount=row.get("amount"),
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

            # 计算派生字段
            k["涨跌"] = round(k["收盘"] - k["前收"], 4)
            k["均价涨跌"] = round(k["平均"] - k["前均"], 4)
            k["涨跌幅度"] = round(k["涨跌"] / k["前收"] * 100, 2) if k["前收"] else 0
            k["均价涨跌幅度"] = round(k["均价涨跌"] / k["前均"] * 100, 2) if k["前均"] else 0
            k["振动价格"] = round(k["最高"] - k["最低"], 4)
            k["振动幅度"] = round(k["振动价格"] / k["前收"] * 100, 2) if k["前收"] else 0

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
    for key in ["SETTLEMENTPRICE", "SETTLE", "settlePrice", "settle_price"]:
        v = row.get(key)
        if v is not None:
            return v
    return 0.0


def _build_kline_dict(date_str: str, exchange: str, code: str,
                      open_price=None, high_price=None, low_price=None,
                      close_price=None, pre_settle=None, settle=None,
                      volume=None, open_interest=None, oi_change=None,
                      amount=None) -> Optional[Dict]:
    """构建统一的K线字典"""
    open_v = _safe_float(open_price)
    high_v = _safe_float(high_price)
    low_v = _safe_float(low_price)
    close_v = _safe_float(close_price)
    pre_v = _safe_float(pre_settle)
    settle_v = _safe_float(settle) if settle else pre_v
    vol_v = _safe_int(volume)
    oi_v = _safe_int(open_interest)
    oi_c_v = _safe_int(oi_change)
    amt_v = _safe_float(amount)

    # 跳过无效数据
    if open_v <= 0 and close_v <= 0:
        return None

    # 某些交易所可能某些字段为0，用已有字段填充
    if high_v <= 0:
        high_v = max(open_v, close_v)
    if low_v <= 0:
        low_v = min(open_v, close_v)
    if close_v <= 0:
        close_v = open_v
    if open_v <= 0:
        open_v = close_v

    # 检查是否为期货指数合约（如 RB00）- 这些不需要
    if _is_future_index(code):
        return None

    # 过滤禁止交易的品种
    product = get_product_code(code)
    if is_forbidden_code(product):
        return None

    # 计算均价
    if vol_v > 0 and amt_v > 0:
        avg = amt_v / vol_v / get_trade_unit(code)
    else:
        avg = (open_v + high_v + low_v + close_v) / 4

    avg = round(avg, 4)
    scale = get_price_scale(exchange, code)

    k = {
        "日期": date_str,
        "代码": code,
        "交易所": exchange.lower(),
        "前收": round(pre_v, scale),
        "前均": round(pre_v, scale),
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
    if pre_v > 0:
        k["涨跌"] = round(k["收盘"] - k["前收"], scale)
        k["涨跌幅度"] = round(k["涨跌"] / pre_v * 100, 2)
        k["均价涨跌"] = round(k["平均"] - k["前均"], scale)
        k["均价涨跌幅度"] = round(k["均价涨跌"] / pre_v * 100, 2)

    # 振动
    k["振动价格"] = round(k["最高"] - k["最低"], scale)
    if pre_v > 0:
        k["振动幅度"] = round(k["振动价格"] / pre_v * 100, 2)

    # 持仓市值 = 持仓量 * 均价 * 交易单位
    unit = get_trade_unit(code)
    k["持仓市值"] = round(oi_v * k["平均"] * unit, 2)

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

def parse_and_generate_klines(exchange: str, year: int = None) -> None:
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
    """
    if exchange not in _PARSERS:
        logger.error(f"不支持的交易所: {exchange}")
        return

    base_dir = get_download_base_dir(exchange)
    if not os.path.isdir(base_dir):
        logger.warning(f"未找到下载目录: {base_dir}")
        return

    # 获取最后更新日期
    last_update_date = _load_last_update_date(exchange, "d")
    if year and last_update_date:
        # 跳过已处理的年份
        if int(last_update_date[:4]) > year:
            return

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
        return

    # 按代码分组并写入文件
    _write_klines_by_code(exchange, all_klines)

    # 生成最后交易日数据
    _generate_last_day_data(exchange)

    # 更新最后处理日期
    if all_klines:
        dates = sorted(set(k["日期"] for k in all_klines))
        if dates:
            _save_last_update_date(exchange, dates[-1])

    logger.info(f"{exchange}: K线数据转换完成")


def _write_klines_by_code(exchange: str, klines: List[Dict]) -> None:
    """按代码分组写入CSV文件"""
    code_groups: Dict[str, List[Dict]] = defaultdict(list)
    for k in klines:
        code_groups[k["代码"]].append(k)

    written_count = 0
    for code, group_klines in code_groups.items():
        sub_dir = get_sub_dir(code, exchange)
        filepath = get_code_data_filepath(exchange, sub_dir, code)
        _ensure_dir(filepath)

        # 转换为DataFrame
        new_df = pd.DataFrame(group_klines)

        # 确保列顺序正确
        for col in KLINE_CSV_HEADER:
            if col not in new_df.columns:
                new_df[col] = 0

        new_df = new_df[KLINE_CSV_HEADER]

        # 合并已有数据
        if os.path.exists(filepath):
            try:
                existing = pd.read_csv(filepath, encoding="utf-8")
                # 确保列一致
                if set(KLINE_CSV_HEADER).issubset(set(existing.columns)):
                    existing = existing[KLINE_CSV_HEADER]
                    combined = pd.concat([existing, new_df], ignore_index=True)
                else:
                    combined = new_df
            except Exception:
                combined = new_df
        else:
            combined = new_df

        # 按日期去重
        if "日期" in combined.columns:
            combined = combined.drop_duplicates(subset=["日期"], keep="last")
            combined = combined.sort_values("日期")

        combined.to_csv(filepath, index=False, encoding="utf-8")
        written_count += 1

    logger.info(f"{exchange}: 写入 {written_count} 个品种文件")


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
                df = pd.read_csv(filepath, encoding="utf-8")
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


# ============================================================
# 最后更新日期管理
# ============================================================

def _load_last_update_date(exchange: str, period: str = "d") -> Optional[str]:
    """
    加载某交易所+周期最后转换日期

    从 {DATA_ROOT}/last/last_date_klines.json 读取。
    键格式: {exchange}_{period}，值格式: "YYYY-MM-DD HH:MM:SS"
    返回日期字符串 "YYYYMMDD" 或 None。
    """
    filepath = get_last_date_klines_file()
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            key = f"{exchange.lower()}_{period}"
            val = data.get(key)
            if val:
                return val[:10].replace("-", "")
        except Exception:
            pass
    return None


def _save_last_update_date(exchange: str, date_str: str,
                            period: str = "d") -> None:
    """
    保存某交易所+周期最后转换日期

    写入 {DATA_ROOT}/last/last_date_klines.json。
    保留文件中的其他键，只更新当前 exchange_period 对应的条目。
    """
    filepath = get_last_date_klines_file()
    _ensure_dir(filepath)

    # 读取已有数据（保留其他交易所的记录）
    data: Dict[str, str] = {}
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass

    # 日期格式: YYYY-MM-DD 15:15:00
    dt = datetime.strptime(date_str, "%Y%m%d")
    formatted = dt.strftime("%Y-%m-%d 15:15:00")

    key = f"{exchange.lower()}_{period}"
    data[key] = formatted

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def _ensure_dir(filepath: str):
    """确保目录存在"""
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)


# ============================================================
# 公开API
# ============================================================

def parse_and_generate_all():
    """解析并生成所有交易所的K线数据"""
    exchanges = ["dce", "czce", "shfe", "ine", "cffex", "gfex",
                 "bse", "szse", "sse", "idx"]
    for ex in exchanges:
        logger.info(f"处理 {ex} K线数据...")
        try:
            parse_and_generate_klines(ex)
        except Exception as e:
            logger.error(f"处理 {ex} 失败: {e}")


if __name__ == "__main__":
    parse_and_generate_all()
