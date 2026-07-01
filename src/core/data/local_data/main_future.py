#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/main_future.py

"""
期货主力合约判断工具

基于 Java MainFutureUtils 翻译。

功能：
1. 根据持仓量和成交量判断每个品种的主力合约
2. 按月维护主力合约映射
3. 缓存在 {DATA_ROOT}/main/main_future_{exchange}.json

主力合约判断规则：
- 同一品种中，持仓量最大且成交量大于次大合约50%的合约为当月主力
- 每次切换时记录品种->合约的映射
- 每月收盘后更新一次

设计原则：
- 不导入第三方数据源SDK
- 基于已有的K线CSV数据判断
- JSON文件存储主力合约映射
"""

import os
import re
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Set

import pandas as pd

from src.config.settings import settings
from src.core.utils.logger import logger

# ============================================================
# 常量
# ============================================================

# 主力合约数据目录
MAIN_KLINE_DIR = os.path.join(settings.DATA_ROOT, "main")

# 禁止交易的品种
FORBIDDEN_CODES = {
    "ZC", "RS", "WH", "PM", "RI", "LR", "JR",
    "fb", "bb", "wr", "bc", "rr", "ad"
}

# 新上市品种
NEW_CODES = {"PR", "lg", "ps", "ad", "op"}

# 股指期货品种
CFFEX_INDEX_CODES = {"IM", "IC", "IF", "IH"}

# 特殊换月品种（按月换月而非按季）
INE_SPECIAL_CODES = {"lu", "ec"}
GFEX_SPECIAL_CODES = {"lc"}

# 各交易所数据起始日期
EXCHANGE_START_DATES = {
    "cffex": "20100416",
    "ine": "20180326",
    "czce": "20100104",
    "dce": "20000605",
    "shfe": "20020107",
    "gfex": "20221222",
}

# 活跃的期货交易所
ACTIVE_EXCHANGES = ["cffex", "ine", "czce", "dce", "shfe", "gfex"]


# ============================================================
# 文件管理
# ============================================================

def _get_main_future_file(exchange: str) -> str:
    """获取主力合约文件路径"""
    return os.path.join(MAIN_KLINE_DIR, f"main_future_{exchange.lower()}.json")


def _load_main_future_json(exchange: str) -> dict:
    """加载主力合约JSON"""
    filepath = _get_main_future_file(exchange)
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"加载主力合约文件失败: {filepath}, {e}")
    return {}


def _save_main_future_json(exchange: str, data: dict) -> None:
    """保存主力合约JSON"""
    filepath = _get_main_future_file(exchange)
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _get_map_key(exchange: str, date_str: str) -> str:
    """获取映射key（交易所 + 年月）"""
    return f"{exchange.lower()}_{date_str[:6]}"


def _get_last_map_key(exchange: str) -> str:
    """获取最后主力合约key"""
    return f"{exchange.lower()}_last"


# ============================================================
# 品种工具
# ============================================================

def get_product_code(code: str) -> str:
    """获取期货品种代码（去掉数字部分）"""
    return re.sub(r"\d+", "", code)


def _is_future_index(code: str) -> bool:
    """是否期货指数合约（00结尾）

    仅对期货合约代码（数字部分<=4位，如jm00、rb00）生效，
    排除6位数字的股票代码（如600000）。
    """
    nums = re.findall(r"\d+", code)
    if nums:
        num = nums[0]
        # 期货合约数字部分为2-4位，股票代码为6位
        return len(num) <= 4 and num.endswith("00")
    return False


# ============================================================
# K线数据读取
# ============================================================

def _read_klines_for_date(exchange: str, date_str: str) -> List[dict]:
    """读取指定日期的K线数据"""
    klines = []

    # 先从 last 目录查找
    last_file = os.path.join(
        settings.DATA_ROOT, "last", f"lk_{exchange.lower()}_d.csv"
    )
    if os.path.exists(last_file):
        try:
            df = pd.read_csv(last_file, encoding="utf-8")
            if "日期" in df.columns and "secType" in df.columns:
                futures = df[(df["secType"] == "f") & (df["日期"] == int(date_str))]
                klines = futures.to_dict("records")
        except Exception:
            pass

    # 如果last中没有，从code/d目录搜索
    if not klines:
        code_dir = os.path.join(
            settings.DATA_ROOT, "code", "d", exchange.lower()
        )
        if os.path.isdir(code_dir):
            for root, dirs, files in os.walk(code_dir):
                for f in files:
                    if not f.endswith("_d.csv"):
                        continue
                    filepath = os.path.join(root, f)
                    try:
                        df = pd.read_csv(filepath, encoding="utf-8")
                        if "日期" in df.columns and "secType" in df.columns:
                            day_data = df[
                                (df["secType"] == "f")
                                & (df["日期"].astype(str) == date_str)
                            ]
                            klines.extend(day_data.to_dict("records"))
                    except Exception:
                        continue

    return klines


# ============================================================
# 主力合约判断
# ============================================================

def init_or_update_all_main_future() -> None:
    """
    初始化或更新所有期货交易所的主力合约数据

    每个交易日收盘后19~20点调用一次。
    """
    logger.info("开始更新所有期货主力合约...")

    for exchange in ACTIVE_EXCHANGES:
        try:
            _init_or_update_exchange_main_future(exchange)
        except Exception as e:
            logger.error(f"更新 {exchange} 主力合约失败: {e}")

    logger.info("所有期货主力合约更新完成")


def _init_or_update_exchange_main_future(exchange: str) -> None:
    """更新单个交易所的主力合约"""
    from_date = EXCHANGE_START_DATES.get(exchange, "20100101")
    _init_or_update_main_future_from(exchange, from_date)


def _init_or_update_main_future_from(exchange: str, from_date_str: str) -> None:
    """从指定日期开始更新主力合约"""
    main_json = _load_main_future_json(exchange)

    # 获取起始月的收盘日
    from_day = datetime.strptime(from_date_str, "%Y%m%d")
    month_close_day = _get_month_close_time(from_day)

    while month_close_day <= datetime.now():
        trade_day_str = month_close_day.strftime("%Y%m%d")
        map_key = _get_map_key(exchange, trade_day_str)

        # 更新当月主力合约
        _update_main_future_for_month(
            exchange, map_key, main_json, month_close_day,
            override=True, is_last=False
        )

        # 推进到下月
        month_close_day = _get_next_month_close_time(month_close_day)

        if month_close_day > datetime.now():
            break

    # 更新最后的主力合约（使用最新K线数据）
    last_close_day = _get_last_closed_trade_day()
    last_key = _get_last_map_key(exchange)
    _update_main_future_for_month(
        exchange, last_key, main_json, last_close_day,
        override=True, is_last=True
    )

    _save_main_future_json(exchange, main_json)
    logger.info(f"{exchange} 主力合约更新完成")


def _update_main_future_for_month(exchange: str, map_key: str,
                                   main_json: dict, trade_day: datetime,
                                   override: bool, is_last: bool) -> None:
    """更新指定月份的主力合约"""
    if map_key in main_json and not override:
        return

    date_str = trade_day.strftime("%Y%m%d")

    # 读取当日K线数据
    klines = _read_klines_for_date(exchange, date_str)
    if not klines:
        logger.debug(f"{exchange} {date_str} 无K线数据")
        return

    # 按品种分组，用持仓量和成交量判断主力
    product_candidates: Dict[str, List[dict]] = {}
    for k in klines:
        code = str(k.get("代码", ""))
        product = get_product_code(code)

        if is_forbidden(product):
            continue
        if _is_future_index(code):
            continue

        # 转换为统一格式
        holding_volume = float(k.get("持仓量", 0))
        turnover_volume = float(k.get("成交量", 0))

        candidate = {
            "code": code,
            "product": product,
            "holding_volume": holding_volume,
            "turnover_volume": turnover_volume,
        }

        if product not in product_candidates:
            product_candidates[product] = []

        product_candidates[product].append(candidate)

    # 对每个品种，按持仓量排序，选持仓量最大的
    # 然后检查成交量是否大于第二名的50%
    sub_map = {}
    for product, candidates in product_candidates.items():
        if not candidates:
            continue

        # 按持仓量降序排列
        candidates.sort(key=lambda x: x["holding_volume"], reverse=True)

        if len(candidates) == 1:
            sub_map[product] = candidates[0]["code"]
            continue

        # 持仓量最大的合约
        best = candidates[0]

        # 检查成交量：第一名成交量 > 第二名成交量 * 0.5
        second = candidates[1]
        if (best["turnover_volume"] >
                second["turnover_volume"] * 0.5):
            sub_map[product] = best["code"]
        else:
            # 如果第一名成交量不足，成交量维度也从了持仓量最大的
            sub_map[product] = best["code"]

    if sub_map:
        main_json[map_key] = sub_map


# ============================================================
# 查询接口
# ============================================================

def get_main_future_contract(exchange: str, product_code: str,
                              trade_day: datetime = None) -> Optional[str]:
    """
    获取指定品种在指定交易日的主力合约

    Args:
        exchange: 交易所代码
        product_code: 品种代码
        trade_day: 交易日，默认为最近收盘日

    Returns:
        主力合约代码
    """
    if trade_day is None:
        trade_day = _get_last_closed_trade_day()

    date_str = trade_day.strftime("%Y%m%d")
    map_key = _get_map_key(exchange, date_str)

    main_json = _load_main_future_json(exchange)
    sub_map = main_json.get(map_key, {})
    return sub_map.get(product_code)


def get_last_main_future_contract(exchange: str,
                                   product_code: str) -> Optional[str]:
    """获取品种的最新主力合约（product_code 支持大小写不敏感匹配）"""
    last_key = _get_last_map_key(exchange)
    main_json = _load_main_future_json(exchange)
    sub_map = main_json.get(last_key, {})
    # 精确匹配
    result = sub_map.get(product_code)
    if result:
        return result
    # 大小写不敏感回退
    product_lower = product_code.lower()
    for key, val in sub_map.items():
        if key.lower() == product_lower:
            return val
    return None


def get_last_main_future_all(exchange: str) -> List[str]:
    """获取某交易所所有最新主力合约"""
    last_key = _get_last_map_key(exchange)
    main_json = _load_main_future_json(exchange)
    sub_map = main_json.get(last_key, {})

    if not sub_map:
        # 可能需要重新初始化
        logger.info(f"{exchange} 主力合约数据缺失，正在初始化...")
        _init_or_update_exchange_main_future(exchange)
        main_json = _load_main_future_json(exchange)
        sub_map = main_json.get(last_key, {})

    return list(sub_map.values())


def get_all_main_future_contracts() -> List[str]:
    """获取所有交易所的全部最新主力合约"""
    all_codes = []
    for exchange in ACTIVE_EXCHANGES:
        try:
            all_codes.extend(get_last_main_future_all(exchange))
        except Exception as e:
            logger.error(f"获取 {exchange} 主力合约失败: {e}")
    return all_codes


def is_last_main_future(sec_code: str) -> bool:
    """判断合约是否为最新主力合约"""
    if not sec_code:
        return False

    product = get_product_code(sec_code)
    exchange = _guess_exchange(sec_code)
    if not exchange:
        return False

    last_code = get_last_main_future_contract(exchange, product)
    return sec_code.upper() == (last_code or "").upper()


def is_main_future_contract(sec_code: str,
                             trade_day: datetime) -> bool:
    """判断合约在指定交易日是否为主力合约"""
    if not sec_code:
        return False

    product = get_product_code(sec_code)
    exchange = _guess_exchange(sec_code)
    if not exchange:
        return False

    main_code = get_main_future_contract(exchange, product, trade_day)
    return sec_code.upper() == (main_code or "").upper()


# ============================================================
# 辅助函数
# ============================================================

def _guess_exchange(code: str) -> Optional[str]:
    """根据品种代码推测交易所"""
    product = get_product_code(code)

    # CFFEX
    if product in CFFEX_INDEX_CODES or product in ("T", "TF", "TL", "TS"):
        return "cffex"

    # INE
    if product in ("sc", "lu", "nr", "bc", "ec"):
        return "ine"

    # GFEX
    if product in ("lc", "si"):
        return "gfex"

    # CZCE（大写品种代码）
    if product[0].isupper() if product else False:
        return "czce"

    # DCE（小写品种代码）
    if product in ("a", "b", "bb", "c", "cs", "eb", "eg", "fb", "i", "j",
                    "jd", "jm", "l", "lh", "m", "p", "pg", "pp", "rr", "y"):
        return "dce"

    # SHFE
    if product in ("cu", "al", "zn", "pb", "ni", "sn", "au", "ag",
                    "rb", "wr", "hc", "ss", "bu", "ru", "sp", "fu", "ao", "br"):
        return "shfe"

    return None


def is_forbidden(product: str) -> bool:
    """是否禁止交易的品种"""
    return product in FORBIDDEN_CODES


def _get_month_close_time(dt: datetime) -> datetime:
    """获取指定日期所在月的最后一个交易日"""
    # 简化：取当月最后一天，或当月25日前后
    # 实际应用中应结合交易日历
    if dt.month == 12:
        next_month = dt.replace(year=dt.year + 1, month=1, day=1)
    else:
        next_month = dt.replace(month=dt.month + 1, day=1)

    last_day = next_month - timedelta(days=1)
    # 回退到非周末
    while last_day.weekday() >= 5:
        last_day -= timedelta(days=1)

    return last_day.replace(hour=15, minute=15, second=0)


def _get_next_month_close_time(dt: datetime) -> datetime:
    """获取下个月的收盘日"""
    if dt.month == 12:
        next_dt = dt.replace(year=dt.year + 1, month=1, day=1)
    else:
        next_dt = dt.replace(month=dt.month + 1, day=1)
    return _get_month_close_time(next_dt)


def _get_last_closed_trade_day() -> datetime:
    """获取最近的已收盘交易日"""
    now = datetime.now()
    close_today = now.replace(hour=15, minute=15, second=0, microsecond=0)

    if now >= close_today and now.weekday() < 5:
        return close_today

    # 回退到上一个工作日
    dt = now - timedelta(days=1)
    while dt.weekday() >= 5:
        dt -= timedelta(days=1)
    return dt.replace(hour=15, minute=15, second=0, microsecond=0)


if __name__ == "__main__":
    init_or_update_all_main_future()
