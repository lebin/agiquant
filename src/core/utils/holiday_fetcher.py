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
    """节假日管理器（通用工具，各模块复用）"""

    def __init__(self):
        self._holidays_file = Path(settings.DATA_ROOT).expanduser() / "holidays.json"
        self._legacy_file = Path("data/holidays.json")  # 兼容旧路径
        self._holidays: Dict[str, set] = {}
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

    def is_holiday(self, date: datetime) -> bool:
        """判断指定日期是否为节假日"""
        year_str = str(date.year)
        date_str = date.strftime("%Y-%m-%d")
        if year_str in self._holidays:
            return date_str in self._holidays[year_str]
        return False

    @staticmethod
    def is_weekend(date: datetime) -> bool:
        """判断是否为周末（周六/周日）"""
        return date.weekday() >= 5

    def is_trading_day(self, date: datetime) -> bool:
        """判断是否为交易日（非周末且非节假日）"""
        if self.is_weekend(date):
            return False
        return not self.is_holiday(date)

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
