#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/holiday_fetcher.py

"""
节假日管理器 - 通用工具模块

功能：
1. 加载节假日数据（holidays.json）
2. 判断指定日期是否为节假日/交易日/周末
3. 获取最近已收盘交易日
4. 手动添加/更新节假日数据

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 JSON 文件存储节假日数据
- 各模块统一复用此工具
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, List

from src.config.settings import settings
from src.core.utils.logger import logger


class HolidayManager:
    """节假日管理器（通用工具，各模块复用）

    假日判断逻辑（对标 Java HolidayUtil.java）：
      1. is_weekend(date)           → 周六/周日
      2. is_official_holiday(date)  → 内置固定法定假日: 1/1(元旦), 5/1(劳动节), 10/1(国庆节)
      3. is_other_holiday(date)     → 从文件加载的其他节假日（春节、清明、端午、中秋等）
      4. is_holiday(date)           → 周末 OR 重大假日
      5. is_great_holiday(date)     → 官方假日 OR 其他节假日（重大节假日）
      6. is_trading_day(date)       → 非周末 且 非节假日

    特殊无数据日（对标 SP_NODATA_DAY_MAP / isSpecialNoDataDay）:
      部分交易所的历史日期因特殊原因无数据（如 shfe 20040625 等）
    """

    # 上期所特殊无数据日（对标 Java: SP_NODATA_DAY_MAP）
    SP_NODATA_DAYS = {
        "shfe": {"20040625", "20070604", "20081226", "20090119"},
    }

    def __init__(self):
        self._holidays_file = Path(settings.DATA_ROOT).expanduser() / "holidays.json"
        self._legacy_file = Path("data/holidays.json")  # 兼容旧路径
        self._holidays: Dict[str, set] = {}
        self._no_data_weeks: List[str] = []  # 因长假整周无数据的周（格式: YYYY-WW）
        self._load()

    # ---- 内部加载/保存 ----

    def _load(self):
        """加载节假日数据 - 优先规范路径，回退到旧路径"""
        if self._holidays_file.exists():
            try:
                with open(self._holidays_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._holidays = {k: set(v) for k, v in data.items()}
                logger.debug(f"从规范路径加载节假日: {self._holidays_file}")
                return
            except Exception as e:
                logger.error(f"加载节假日失败: {e}")

        # 回退到旧路径
        if self._legacy_file.exists():
            try:
                with open(self._legacy_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._holidays = {k: set(v) for k, v in data.items()}
                logger.info(f"从旧路径加载节假日: {self._legacy_file}")
                self._save()  # 迁移到规范路径
                return
            except Exception as e:
                logger.error(f"加载节假日失败: {e}")

        # 都不存在，创建空文件
        self._ensure_file_exists()

    def _save(self):
        """保存节假日数据"""
        try:
            self._holidays_file.parent.mkdir(parents=True, exist_ok=True)
            data = {k: sorted(v) for k, v in self._holidays.items()}
            with open(self._holidays_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.debug("节假日数据已保存")
        except Exception as e:
            logger.error(f"保存节假日数据失败: {e}")

    def _ensure_file_exists(self):
        """确保 holidays.json 文件存在"""
        if not self._holidays_file.exists():
            self._holidays_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._holidays_file, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=2, ensure_ascii=False)
            logger.info(f"创建节假日文件: {self._holidays_file}")

    # ---- 查询方法 ----

    def get_holidays(self, year: int) -> List[str]:
        """获取指定年份的节假日列表（YYYY-MM-DD 格式）"""
        year_str = str(year)
        if year_str in self._holidays:
            return sorted(self._holidays[year_str])
        logger.warning(f"本地无 {year} 年节假日数据")
        return []

    # ---- 假日判断（对标 Java HolidayUtil.java） ----

    @staticmethod
    def is_weekend(date: datetime) -> bool:
        """判断是否为周末（周六/周日） — 对标 isWeekend(Calendar c)"""
        return date.weekday() >= 5

    @staticmethod
    def is_saturday(date: datetime) -> bool:
        """判断是否为周六 — 对标 isSaturday(Calendar c)"""
        return date.weekday() == 5

    @staticmethod
    def is_friday(date: datetime) -> bool:
        """判断是否为周五 — 对标 isFriday(Calendar c)"""
        return date.weekday() == 4

    @staticmethod
    def is_monday(date: datetime) -> bool:
        """判断是否为周一 — 对标 isMonday(Calendar c)"""
        return date.weekday() == 0

    @staticmethod
    def is_official_holiday(date: datetime) -> bool:
        """
        判断是否为官方法定假日（内置固定假日）
        对标 isOfficialHoliday(Calendar c):
          1月1日（元旦）、5月1日（劳动节）、10月1日（国庆节）

        注意：此方法不查文件，仅凭日期计算。作为 holidays.json 缺失时的兜底。
        """
        month = date.month
        day = date.day
        if day == 1 and month in (1, 5, 10):
            return True
        return False

    def is_other_holiday(self, date: datetime) -> bool:
        """
        判断是否为其他节假日（从文件加载的节假日）
        对标 isOtherHoliday(String dateStr, boolean useDesc)

        holidays.json 已包含所有年份的完整假日数据（春节、清明、端午、中秋等）。
        """
        year_str = str(date.year)
        date_str = date.strftime("%Y-%m-%d")
        if year_str in self._holidays:
            return date_str in self._holidays[year_str]
        return False

    def is_great_holiday(self, date: datetime) -> bool:
        """
        判断是否为重大节假日（不含周末）
        对标 isGreatHoliday(Calendar c):
          官方假日 (1/1, 5/1, 10/1) OR 其他节假日（从文件加载的春节、清明等）

        重大节假日前/后通常没有夜盘交易。
        """
        return self.is_official_holiday(date) or self.is_other_holiday(date)

    def is_holiday(self, date: datetime) -> bool:
        """
        判断是否为节假日（含周末 + 重大节假日）
        对标 isHoliday(Calendar c):
          isWeekend(c) ? true : isGreatHoliday(c)

        即：周末 OR (官方假日 OR 其他节假日)
        """
        if self.is_weekend(date):
            return True
        return self.is_great_holiday(date)

    def is_weekend_or_official_holiday(self, date: datetime) -> bool:
        """
        判断是否周末或法定假日（不含文件中的其他节假日）
        对标 isWeekendOrOfficialHoliday(Calendar c)
        """
        if self.is_weekend(date):
            return True
        return self.is_official_holiday(date)

    def is_trading_day(self, date: datetime) -> bool:
        """
        判断是否为交易日
        对标 TradeDayUtil.isTradeDay(Date tradeDay):
          !HolidayUtil.isHoliday(tradeDay) → 非周末且非节假日
        """
        return not self.is_holiday(date)

    # ---- 特殊无数据日 / 无数据周 ----

    @classmethod
    def is_special_no_data_day(cls, exchange: str, date: datetime) -> bool:
        """
        判断指定交易所某日是否为特殊无数据日
        对标 isSpecialNoDataDay(Exchange exchange, String dayStr)

        部分交易所历史上有特殊停市日（如 shfe 20040625, 20070604 等）。
        """
        exchange_lower = exchange.lower()
        if exchange_lower in cls.SP_NODATA_DAYS:
            return date.strftime("%Y%m%d") in cls.SP_NODATA_DAYS[exchange_lower]
        return False

    def is_no_data_week(self, date: datetime) -> bool:
        """
        判断指定日期所在周是否为无数据周（因长假整周无交易）
        对标 isNoDataWeek(Calendar c):

        从周五往回检查整周是否都是假日，如果是则整周无数据。
        """
        # 将日期调整到周五
        c = date
        weekday = c.weekday()
        if weekday != 4:  # 不是周五
            delta = 4 - weekday
            c = c + timedelta(days=delta)

        # 从周五倒推到周日，检查是否每天都为假日
        check_date = c
        for _ in range(0, 6):  # 周五、四、三、二、一、日
            if not self.is_holiday(check_date):
                return False
            check_date = check_date - timedelta(days=1)
        return True

    # ---- 重大节假日前/后判断 ----

    def is_before_great_holiday(self, date: datetime, y_day: int = 1) -> bool:
        """
        判断是否在重大节假日前夕（提前 y_day 个交易日）
        对标 isBeforeGreatHoliday(Calendar c, int yDay):

        yDay 跳过的周六/周日不算，仅计算交易日。
        若当前小时 >= 21，则 yDay 额外 +1（夜盘开始即算次日）。
        """
        c = date
        # 21:00 后视为下一个交易日（期货夜盘）
        if date.hour >= 21:
            y_day = y_day + 1

        i = 0
        while i < y_day:
            c = c + timedelta(days=1)
            if self.is_weekend(c):
                continue  # 跳过周末，不计入 yDay
            if self.is_great_holiday(c):
                return True
            i += 1
        return False

    def is_after_great_holiday(self, date: datetime, y_day: int = 1) -> bool:
        """
        判断是否在重大节假日后（后 y_day 个交易日）
        对标 isAfterGreatHoliday(Calendar c, int yDay):

        周一的补偿（周五到周一跳过2天），周日的补偿（跳过1天）。
        若当前小时 >= 21，则视为已进入次日。
        """
        c = date
        weekday = c.weekday()
        actual_hour = c.hour

        # 确定回退起始偏移天数
        if weekday == 0:  # 周一 → 周五只需回退1天（跳过周末）
            x_day = 2
        elif weekday == 6:  # 周日
            x_day = 1
        else:
            x_day = 0

        x_day = x_day + y_day

        # 非周末且 >= 21:00 → 视为次日，少回退1天
        if weekday not in (5, 6) and actual_hour >= 21:
            x_day = x_day - 1

        for i in range(1, x_day + 1):
            c = c - timedelta(days=1)
            if self.is_great_holiday(c):
                return True
        return False

    # ---- 交易日时间工具 ----

    def get_last_closed_trade_day(self,
                                   ref_time: Optional[datetime] = None) -> datetime:
        """
        获取截止指定时间的最近已收盘交易日

        交易日收盘时间统一为 15:15:00。从参考时间往回找，
        返回第一个已收盘的交易日 datetime。

        Args:
            ref_time: 参考时间，默认为当前时间

        Returns:
            datetime 对象，日期为最近已收盘交易日，时间固定为 15:15:00

        Examples:
            # 周五 16:00 → 返回周五 15:15:00
            # 周一 10:00（未收盘）→ 返回上周五 15:15:00
            # 周六 10:00 → 返回上周五 15:15:00（如果周五是交易日）
        """
        if ref_time is None:
            ref_time = datetime.now()

        close_time = ref_time.replace(hour=15, minute=15, second=0, microsecond=0)
        current = ref_time.replace(hour=0, minute=0, second=0, microsecond=0)

        # 如果当前已过收盘时间且今天是交易日，返回今天
        if ref_time >= close_time and self.is_trading_day(current):
            return current.replace(hour=15, minute=15, second=0)

        # 从昨天开始往回找
        current = current - timedelta(days=1)
        while True:
            if self.is_trading_day(current):
                return current.replace(hour=15, minute=15, second=0)
            current = current - timedelta(days=1)

    # ---- 写入方法 ----

    def add_holiday(self, date_str: str):
        """
        添加节假日（从下载过程中自动标记）

        Args:
            date_str: 日期字符串，格式 "YYYYMMDD"
        """
        dt = datetime.strptime(date_str, "%Y%m%d")
        year_str = str(dt.year)
        date_iso = dt.strftime("%Y-%m-%d")
        if year_str not in self._holidays:
            self._holidays[year_str] = set()
        self._holidays[year_str].add(date_iso)

    def update_holidays(self, year: int, holidays: List[str]):
        """
        手动更新指定年份的节假日

        Args:
            year: 年份
            holidays: 节假日列表（YYYY-MM-DD 格式）
        """
        if not holidays:
            logger.warning(f"更新 {year} 年节假日数据为空，跳过")
            return
        self._holidays[str(year)] = set(holidays)
        self._save()
        logger.info(f"手动更新 {year} 年节假日: {len(holidays)} 天")

    def refresh_all(self):
        """刷新所有年份的节假日数据（保留接口，由用户手动更新）"""
        years = list(self._holidays.keys())
        if not years:
            current_year = datetime.now().year
            years = [str(y) for y in range(current_year - 1, current_year + 3)]
        for year_str in years:
            year = int(year_str)
            logger.info(f"刷新 {year} 年节假日数据...")
            # 实际生产环境中可接入外部 API
            # 这里仅保留接口，由用户手动更新
        self._save()
        logger.info("节假日数据刷新完成")

    def save(self):
        """持久化节假日数据到文件"""
        self._save()


# ============================================================
# 全局单例
# ============================================================

# 主单例（推荐使用）
holiday_manager = HolidayManager()

# 兼容旧名称
holiday_fetcher = holiday_manager
HolidayFetcher = HolidayManager
