#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/local_data/tradeday_util.py

"""
交易日工具 — 对标 Java TradeDayUtil.java

提供交易日计算、收盘时间判断、夜盘时间判断等工具函数。
所有假日判断委托给 holiday_util.holiday_manager。
"""

from datetime import datetime, timedelta
from typing import Optional

from src.core.utils.holiday_util import holiday_manager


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


def get_last_closed_trade_day(ref_time: Optional[datetime] = None) -> datetime:
    """
    获取截止指定时间的最近已收盘交易日
    对标 TradeDayUtil.getLastClosedTradeDay():

      - 如果最近交易日已收盘 → 返回该交易日 15:15
      - 如果最近交易日未收盘 → 返回上一个交易日 15:15

    Args:
        ref_time: 参考时间，默认为当前时间

    Returns:
        datetime 对象，日期为最近已收盘交易日，时间固定为 15:15:00
    """
    if ref_time is None:
        ref_time = datetime.now()

    today_close = get_last_trade_day_close_time(0)
    if ref_time > today_close:
        # 最近交易日已收盘
        return today_close
    else:
        # 还未收盘 → 返回上一个交易日
        return get_last_trade_day_close_time(1)


# ---- 交易日状态判断 ----

def is_trade_day(date: Optional[datetime] = None) -> bool:
    """
    判断是否为交易日
    对标 TradeDayUtil.isTradeDay(Date tradeDay):
      !HolidayUtil.isHoliday(tradeDay)
    """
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
