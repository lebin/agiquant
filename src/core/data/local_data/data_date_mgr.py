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
# 日期工具函数（对标 Java TradeDayUtil.java）
# ============================================================

def get_next_day(date_str: str) -> datetime:
    """获取指定日期的下一天"""
    dt = datetime.strptime(date_str, "%Y%m%d")
    return dt + timedelta(days=1)


def get_next_trade_day(date_str: str) -> datetime:
    """
    获取下一个交易日（跳过周末和节假日）
    对标 TradeDayUtil.getNextTradeDay(Calendar c):
      c.add(DAY_OF_YEAR, 1);
      while HolidayUtil.isHoliday(c) { c.add(DAY_OF_YEAR, 1); }
      setHour(c, 15, 15);

    返回值包含日期信息，时间固定为 00:00（供调用方按需设置）。
    """
    from src.core.utils.holiday_fetcher import holiday_manager
    dt = datetime.strptime(date_str, "%Y%m%d")
    dt += timedelta(days=1)
    while holiday_manager.is_holiday(dt):
        dt += timedelta(days=1)
    return dt


def get_last_trade_day(date: datetime, this_week_only: bool = False,
                       back_day_number: int = 0) -> datetime:
    """
    获取指定日期之前或当日的最近交易日
    对标 getLastTradeDay(Calendar c, boolean thisWeekOnly, int backDayNumber):

    递归规则：
      - 如果当天是假日: 
          thisWeekOnly=False → 任何时候都往前回退1天
          thisWeekOnly=True  → 只有非周日才回退（遇到周日停止）
      - 如果是交易日:
          backDayNumber=0 → 直接返回当前日期
          backDayNumber>0 → 往前找前一个交易日，然后递归(backDayNumber-1)

    Returns:
        datetime 对象，只含日期部分 (小时/分钟归零)
    """
    from src.core.utils.holiday_fetcher import holiday_manager

    c = date.replace(hour=0, minute=0, second=0, microsecond=0)
    if holiday_manager.is_holiday(c):
        # 假日 → 回退
        # thisWeekOnly: Java 中 DAY_OF_WEEK > SUNDAY 即非周日才回退
        # Python weekday(): 0=Mon ... 6=Sun, 非周日 = 0-5
        if not this_week_only or c.weekday() != 6:
            c = c - timedelta(days=1)
            c = get_last_trade_day(c, this_week_only, back_day_number)
    else:
        # 交易日
        if back_day_number > 0:
            c = c - timedelta(days=1)
            while holiday_manager.is_holiday(c):
                c = c - timedelta(days=1)
            c = get_last_trade_day(c, this_week_only, back_day_number - 1)
    return c


def get_last_trade_day_close_time_before(date: datetime,
                                          back_day_number: int = 0) -> datetime:
    """
    获取指定日期之前的最近交易日收盘时间 (15:15)
    对标 getLastTradeDayCloseTime(Calendar c, int backDayNumber):

    Args:
        date: 参考日期
        back_day_number: 回退的交易天数。0=最近交易日收盘时间, 1=倒数第2个, ...

    Returns:
        datetime 对象，时间固定为 15:15:00
    """
    from src.core.utils.holiday_fetcher import holiday_manager

    c = date.replace(hour=0, minute=0, second=0, microsecond=0)
    if holiday_manager.is_holiday(c):
        # 如果当天是假日，回退到最近交易日
        c = c - timedelta(days=1)
        while holiday_manager.is_holiday(c):
            c = c - timedelta(days=1)

    # 如果 back_day_number > 0，继续回退指定天数
    if back_day_number > 0:
        c = get_last_trade_day(c, this_week_only=False,
                               back_day_number=back_day_number)

    return c.replace(hour=15, minute=15, second=0)


def get_last_trade_day_close_time(back_day_number: int = 0) -> datetime:
    """
    获取当前时间的最近已收盘交易日
    对标 getLastTradeDayCloseTime() / getLastTradeDayCloseTime(int backDayNumber):

    结合 getCurrentTradeDay 的 21:00 分界逻辑：
    - 21:00 之后 → 当日为 "当前交易日"（夜盘开始），
      收盘时间指的是 今天 15:15（如果今天是交易日）
    - 21:00 之前 → 收盘时间指的是 最近已收盘交易日

    Args:
        back_day_number: 回退的交易天数。0=最近交易日, 1=上个, ...
    """
    from src.core.utils.holiday_fetcher import holiday_manager
    now = datetime.now()
    hour = now.hour
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    if hour >= 21:
        # 夜盘已开始 → 当前交易日是今天
        if not holiday_manager.is_holiday(today):
            if back_day_number == 0:
                # 今天 15:15 是最近已收盘时间
                return today.replace(hour=15, minute=15, second=0)
            else:
                return get_last_trade_day_close_time_before(today, back_day_number)
        # 今天不是交易日 → 回退
        return get_last_trade_day_close_time_before(today, back_day_number)

    elif now >= today.replace(hour=15, minute=15):
        # 15:15 ~ 20:59:59: 今天已收盘
        if not holiday_manager.is_holiday(today):
            if back_day_number == 0:
                return today.replace(hour=15, minute=15, second=0)
            else:
                return get_last_trade_day_close_time_before(today, back_day_number)
        return get_last_trade_day_close_time_before(today, back_day_number)

    else:
        # 还没到 15:15 → 回退到上一个交易日
        return get_last_trade_day_close_time_before(today, back_day_number)


def get_current_trade_day(date: Optional[datetime] = None) -> datetime:
    """
    获取当前交易日（考虑 21:00 夜盘分界）
    对标 TradeDayUtil.getCurrentTradeDay(Date tradeDay):

      int h = c.get(HOUR_OF_DAY);
      if (h >= 21) → getNextTradeDate(tradeDay);    // 夜盘开始 → 下个交易日
      else          → getLastTradeDayCloseTime(0);   // 当前/最近交易日收盘时间

    21:00 之后视为进入下一个交易日（期货夜盘使用）。
    Args:
        date: 参考时间，None 表示当前时间
    Returns:
        datetime 对象，时间固定为 15:15:00（对标 Java setHour 15:15）
    """
    from src.core.utils.holiday_fetcher import holiday_manager

    if date is None:
        date = datetime.now()

    hour = date.hour
    if hour >= 21:
        # 夜盘开始 → 下个交易日的收盘时间
        next_date = datetime.strptime(date.strftime("%Y%m%d"), "%Y%m%d")
        next_date += timedelta(days=1)
        while holiday_manager.is_holiday(next_date):
            next_date += timedelta(days=1)
        return next_date.replace(hour=15, minute=15, second=0)
    else:
        return get_last_trade_day_close_time_before(date, 0)


# ---- 交易日状态判断 ----

def is_trade_day(date: Optional[datetime] = None) -> bool:
    """
    判断是否为交易日
    对标 TradeDayUtil.isTradeDay(Date tradeDay):
      !HolidayUtil.isHoliday(tradeDay)
    """
    from src.core.utils.holiday_fetcher import holiday_manager
    if date is None:
        date = datetime.now()
    return not holiday_manager.is_holiday(date)


def is_trade_day_today() -> bool:
    """判断今天是否为交易日 — 对标 isTradeDayToday()"""
    return is_trade_day(datetime.now())


def is_trade_day_close(trade_day: Optional[datetime] = None) -> bool:
    """
    判断传入的交易日期是否已经收盘
    对标 isTradeDayClose(Date tradeDay, Date todayCloseTime):

    - 同一天: 当前时间需 > 当天 15:15
    - 不同天: tradeDay 在 todayCloseTime 之前即可
    """
    now = datetime.now()
    if trade_day is None:
        trade_day = now

    today_close = get_last_trade_day_close_time(0)

    if _is_same_day(trade_day, today_close):
        # 同一天 → 检查现在是否已过收盘时间
        return now > today_close
    else:
        # 历史日期 → 只要在收盘时间之前就是已收盘
        return trade_day < today_close


def is_close_time_of_stock(date: Optional[datetime] = None) -> bool:
    """
    判断是否股票非交易时间（即不是连续竞价时间）
    对标 isCloseTimeOfStock(Calendar c):

    非交易时间: hour < 9 或 hour >= 15, 或 11:30-13:00, 或 9:00-9:30

    Returns:
        True: 闭市/非交易时间
        False: 交易时间内
    """
    if date is None:
        date = datetime.now()

    hour = date.hour
    minute = date.minute

    if hour < 9 or hour >= 15:
        return True
    elif hour == 12:
        return True
    elif hour == 11 and minute >= 30:
        return True
    elif hour == 9 and minute < 30:
        return True

    return False


def is_night_time(date: Optional[datetime] = None) -> bool:
    """
    判断是否夜盘时间 (21:00 – 次日 3:00)
    对标 TradeDayUtil.isNightTime(Calendar c):
      hour >= 21 || hour < 3
    """
    if date is None:
        date = datetime.now()
    hour = date.hour
    return hour >= 21 or hour < 3


def calculate_trade_day_number(from_date: datetime) -> int:
    """
    计算指定日期到最近交易日之间的交易天数
    对标 calculateTrateDayNumber(Date fromDate):

    从 fromDate 的下一天开始，数到最近交易日（不含）
    """
    from src.core.utils.holiday_fetcher import holiday_manager

    last_trade_day = get_last_trade_day_close_time(0)
    if _is_same_day(from_date, last_trade_day):
        return 0

    diff = 0
    next_day = from_date.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)

    while next_day < last_trade_day.replace(hour=0, minute=0, second=0, microsecond=0):
        if not holiday_manager.is_holiday(next_day):
            diff += 1
        next_day += timedelta(days=1)

    return diff


# ---- 辅助函数 ----

def _is_same_day(d1: datetime, d2: datetime) -> bool:
    """判断两个 datetime 是否为同一天"""
    return (d1.year == d2.year and d1.month == d2.month and d1.day == d2.day)


def _set_hour(dt: datetime, hour: int, minute: int = 0,
              second: int = 0) -> datetime:
    """设置时间的时分秒 — 对标 setHour / setDateTime"""
    return dt.replace(hour=hour, minute=minute, second=second, microsecond=0)


def clear_cache() -> None:
    """清除内存缓存（主要用于测试）"""
    global _last_download_date_cache, _download_dates_loaded, _download_dates_data
    _last_download_date_cache.clear()
    _download_dates_loaded = False
    _download_dates_data.clear()
