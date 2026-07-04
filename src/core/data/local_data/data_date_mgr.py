#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/data_date_mgr.py

"""
统一日期管理器

集中管理所有与更新、下载日期相关的逻辑，供 kline_convert.py、
kline_download.py、data_checker.py 等模块复用。

管理两类日期记录：
1. 交易所级别最后转换日期 → data/last/last_date_klines.json
   键: {exchange}_{period}  值: "YYYY-MM-DD HH:MM:SS"
2. 品种级别最后下载日期   → data/last/last_download_klines.json
   键: {exchange}_{period}_{code}  值: "YYYY-MM-DD HH:MM:SS"

同时提供日期工具函数（下一天、下一交易日、最近交易收盘时间等）。
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple

from src.config.settings import settings

# ============================================================
# 模块级缓存（品种级别下载日期的内存缓存，避免重复读文件）
# ============================================================
_last_download_date_cache: Dict[Tuple[str, str, str], str] = {}
_download_dates_loaded: bool = False
_download_dates_data: Dict[str, str] = {}


# ============================================================
# 路径工具
# ============================================================

def get_last_date_klines_file() -> str:
    """交易所级别最后转换日期记录文件"""
    return os.path.join(settings.DATA_ROOT, "last", "last_date_klines.json")


def get_last_download_klines_file() -> str:
    """品种级别最后下载日期记录文件"""
    return os.path.join(settings.DATA_ROOT, "last", "last_download_klines.json")


# ============================================================
# 交易所级别最后转换日期 (last_date_klines.json)
# ============================================================

def load_exchange_last_dates() -> Dict[str, str]:
    """
    加载 last_date_klines.json 全部数据

    Returns:
        {exchange_period: "YYYY-MM-DD HH:MM:SS", ...}
        例: {"sse_d": "2026-06-26 15:15:00", ...}
    """
    filepath = get_last_date_klines_file()
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_exchange_last_dates(data: Dict[str, str]) -> None:
    """持久化写入 last_date_klines.json"""
    filepath = get_last_date_klines_file()
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def get_exchange_last_date(exchange: str, period: str = "d") -> Optional[str]:
    """
    获取某交易所最后转换日期

    Args:
        exchange: 交易所代码 (如 sse, szse, dce, idx 等)
        period: 周期 (默认 "d")

    Returns:
        日期字符串 "YYYYMMDD" 或 None
    """
    data = load_exchange_last_dates()
    key = f"{exchange.lower()}_{period}"
    val = data.get(key)
    if val:
        return val[:10].replace("-", "")
    return None


def set_exchange_last_date(exchange: str, date_str: str,
                           period: str = "d") -> None:
    """
    设置某交易所最后转换日期

    Args:
        exchange: 交易所代码
        date_str: 日期 "YYYYMMDD"
        period: 周期 (默认 "d")
    """
    filepath = get_last_date_klines_file()
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)

    # 读取已有数据（保留其他交易所的记录）
    data = load_exchange_last_dates()

    # 格式化为 "YYYY-MM-DD 15:15:00"
    dt = datetime.strptime(date_str, "%Y%m%d")
    formatted = dt.strftime("%Y-%m-%d 15:15:00")

    key = f"{exchange.lower()}_{period}"
    data[key] = formatted

    save_exchange_last_dates(data)


def get_all_exchange_last_dates() -> Dict[str, str]:
    """
    获取所有交易所最后转换日期的汇总

    Returns:
        {exchange_name: "YYYYMMDD", ...}
        将各周期（如 sse_d）汇总为交易所级别，取最新日期
    """
    data = load_exchange_last_dates()
    result: Dict[str, str] = {}
    for key, val in data.items():
        # key 格式: exchange_period
        parts = key.rsplit("_", 1)
        if len(parts) == 2:
            exchange = parts[0]
            date_str = val[:10].replace("-", "")
            if exchange not in result or date_str > result[exchange]:
                result[exchange] = date_str
    return result


# ============================================================
# 品种级别最后下载日期 (last_download_klines.json)
# ============================================================

def _ensure_download_loaded() -> None:
    """确保下载日期数据已加载到内存"""
    global _download_dates_loaded, _download_dates_data
    if not _download_dates_loaded:
        filepath = get_last_download_klines_file()
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    _download_dates_data = json.load(f)
            except Exception:
                _download_dates_data = {}
        _download_dates_loaded = True


def load_download_dates() -> Dict[str, str]:
    """
    加载 last_download_klines.json 全部数据

    Returns:
        {exchange_period_code: "YYYY-MM-DD HH:MM:SS", ...}
    """
    _ensure_download_loaded()
    return dict(_download_dates_data)


def save_download_dates(data: Dict[str, str]) -> None:
    """持久化写入 last_download_klines.json"""
    global _download_dates_data
    filepath = get_last_download_klines_file()
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    # 按 key 排序后写入，方便 diff
    sorted_data = dict(sorted(data.items()))
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(sorted_data, f, ensure_ascii=False, indent=4)
    _download_dates_data = sorted_data


def get_download_date(exchange: str, period: str, code: str) -> Optional[str]:
    """
    获取某只证券最后下载日期

    优先从内存缓存读取，再从 last_download_klines.json 读取。

    Args:
        exchange: 交易所代码
        period: 周期
        code: 证券代码

    Returns:
        日期字符串 "YYYYMMDD" 或 None
    """
    cache_key = (exchange, period, code)
    if cache_key in _last_download_date_cache:
        return _last_download_date_cache[cache_key]

    _ensure_download_loaded()
    key = f"{exchange}_{period}_{code}"
    val = _download_dates_data.get(key)
    if val:
        date_str = val[:10].replace("-", "")
        _last_download_date_cache[cache_key] = date_str
        return date_str

    return None


def set_download_date(exchange: str, period: str, code: str,
                      date: datetime) -> None:
    """
    设置某只证券最后下载日期

    同时更新内存缓存和持久化文件。

    Args:
        exchange: 交易所代码
        period: 周期
        code: 证券代码
        date: 下载日期（datetime 对象）
    """
    global _download_dates_data
    cache_key = (exchange, period, code)
    date_str = date.strftime("%Y%m%d")
    _last_download_date_cache[cache_key] = date_str

    # 持久化写入
    formatted = date.strftime("%Y-%m-%d 15:15:00")
    key = f"{exchange}_{period}_{code}"
    _ensure_download_loaded()
    _download_dates_data[key] = formatted
    save_download_dates(_download_dates_data)


# ============================================================
# 交易所级别下载日期 (last_download_klines.json)
# 期货数据按交易所整体下载，无法按单个品种追踪，
# 使用 {exchange}_{period} 作为键（不含 code）
# ============================================================

def get_exchange_download_date(exchange: str, period: str = "d") -> Optional[str]:
    """
    获取某交易所级别最后下载日期（用于期货等按交易所整体下载的场景）

    Args:
        exchange: 交易所代码 (如 dce, czce, shfe 等)
        period: 周期 (默认 "d")

    Returns:
        日期字符串 "YYYYMMDD" 或 None
    """
    _ensure_download_loaded()
    key = f"{exchange}_{period}"
    val = _download_dates_data.get(key)
    if val:
        return val[:10].replace("-", "")
    return None


def set_exchange_download_date(exchange: str, date: datetime,
                                period: str = "d") -> None:
    """
    设置某交易所级别最后下载日期（用于期货等按交易所整体下载的场景）

    Args:
        exchange: 交易所代码
        date: 下载日期（datetime 对象）
        period: 周期 (默认 "d")
    """
    global _download_dates_data
    formatted = date.strftime("%Y-%m-%d 15:15:00")
    key = f"{exchange}_{period}"
    _ensure_download_loaded()
    _download_dates_data[key] = formatted
    save_download_dates(_download_dates_data)


def get_most_recent_download_date() -> Optional[str]:
    """
    获取所有品种中最新的下载日期

    Returns:
        日期字符串 "YYYYMMDD" 或 None
    """
    _ensure_download_loaded()
    latest = None
    for val in _download_dates_data.values():
        date_str = val[:10].replace("-", "")
        if latest is None or date_str > latest:
            latest = date_str
    return latest


# ============================================================
# 扫描下载目录获取日期（通过解析原始文件名）
# ============================================================

def scan_download_dir_date(exchange: str) -> Optional[str]:
    """
    获取交易所最后下载日期

    优先从 last_date_klines.json 读取已转换日期，
    如果不存在则回退到扫描原始下载目录中的文件名。

    Args:
        exchange: 交易所代码

    Returns:
        日期字符串 "YYYYMMDD" 或 None
    """
    # 优先从 last_date_klines.json 读取交易所级别的最后转换/下载日期
    last_date = get_exchange_last_date(exchange)
    if last_date:
        return last_date

    # fallback: 扫描原始下载目录
    from src.core.data.local_data.path_utils import get_download_base_dir
    base_dir = get_download_base_dir(exchange)
    if not os.path.exists(base_dir):
        return None

    latest_date = None
    for root, dirs, files in os.walk(base_dir):
        for f in sorted(files, reverse=True):
            if f.endswith(".txt"):
                # 解析文件名中的日期: {exchange}_d_{date}.txt
                try:
                    parts = f.replace(".txt", "").split("_")
                    if len(parts) >= 3:
                        date_str = parts[-1]
                        if len(date_str) == 8 and date_str.isdigit():
                            if latest_date is None or date_str > latest_date:
                                latest_date = date_str
                except Exception:
                    pass

    return latest_date


# ============================================================
# 日期工具函数
# ============================================================

def get_next_day(date_str: str) -> datetime:
    """获取指定日期的下一天"""
    dt = datetime.strptime(date_str, "%Y%m%d")
    return dt + timedelta(days=1)


def get_next_trade_day(date_str: str) -> datetime:
    """获取下一个交易日（跳过周末和节假日）"""
    from src.core.utils.holiday_fetcher import holiday_manager
    dt = datetime.strptime(date_str, "%Y%m%d")
    dt += timedelta(days=1)
    while holiday_manager.is_weekend(dt) or holiday_manager.is_holiday(dt):
        dt += timedelta(days=1)
    return dt


def get_last_trade_day_close_time() -> datetime:
    """获取最近交易日收盘时间 (15:15)"""
    from src.core.utils.holiday_fetcher import holiday_manager
    now = datetime.now()
    close_today = now.replace(hour=15, minute=15, second=0, microsecond=0)
    if now >= close_today:
        # 今天已收盘
        if holiday_manager.is_weekend(now) or holiday_manager.is_holiday(now):
            return get_last_trade_day_close_time_before(now)
        return close_today
    else:
        return get_last_trade_day_close_time_before(now)


def get_last_trade_day_close_time_before(date: datetime) -> datetime:
    """获取指定日期之前的最近交易日收盘时间"""
    from src.core.utils.holiday_fetcher import holiday_manager
    dt = date - timedelta(days=1)
    while holiday_manager.is_weekend(dt) or holiday_manager.is_holiday(dt):
        dt -= timedelta(days=1)
    return dt.replace(hour=15, minute=15, second=0, microsecond=0)


def clear_cache() -> None:
    """清除内存缓存（主要用于测试）"""
    global _last_download_date_cache, _download_dates_loaded, _download_dates_data
    _last_download_date_cache.clear()
    _download_dates_loaded = False
    _download_dates_data.clear()
