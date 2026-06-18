#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/holiday_fetcher.py

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from src.config.settings import settings
from src.core.utils.logger import logger


class HolidayFetcher:
    """节假日管理器 - 遵循本地K线数据使用规范"""

    def __init__(self):
        data_root = Path(settings.DATA_ROOT).expanduser()
        self.holidays_file = data_root / "holidays.json"
        self._legacy_file = Path("data/holidays.json")  # 兼容旧路径
        self.holidays: Dict[str, List[str]] = {}
        self._load_holidays()

    def _load_holidays(self):
        """加载节假日数据 - 优先使用规范路径"""
        # 1. 优先从规范路径加载
        if self.holidays_file.exists():
            try:
                with open(self.holidays_file, 'r', encoding='utf-8') as f:
                    self.holidays = json.load(f)
                logger.debug(f"从规范路径加载节假日: {self.holidays_file}")
                return
            except Exception as e:
                logger.error(f"加载节假日失败: {e}")

        # 2. 回退到旧路径（兼容性）
        if self._legacy_file.exists():
            try:
                with open(self._legacy_file, 'r', encoding='utf-8') as f:
                    self.holidays = json.load(f)
                logger.info(f"从旧路径加载节假日: {self._legacy_file}")
                # 迁移到规范路径
                self._save_holidays()
                return
            except Exception as e:
                logger.error(f"加载节假日失败: {e}")

        # 3. 都不存在，创建空文件
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """确保 holidays.json 文件存在"""
        if not self.holidays_file.exists():
            self.holidays_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.holidays_file, 'w', encoding='utf-8') as f:
                json.dump({}, f, indent=2, ensure_ascii=False)
            logger.info(f"创建节假日文件: {self.holidays_file}")

    def _save_holidays(self):
        """保存节假日数据"""
        try:
            self.holidays_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.holidays_file, 'w', encoding='utf-8') as f:
                json.dump(self.holidays, f, indent=2, ensure_ascii=False)
            logger.debug("节假日数据已保存")
        except Exception as e:
            logger.error(f"保存节假日数据失败: {e}")

    def _fetch_holidays_from_network(self, year: int) -> List[str]:
        """从网络获取节假日（暂不实现，保留接口）"""
        return []

    def get_holidays(self, year: int) -> List[str]:
        """获取指定年份的节假日"""
        year_str = str(year)

        if year_str in self.holidays:
            logger.debug(f"从本地获取 {year} 年节假日: {len(self.holidays[year_str])} 天")
            return self.holidays[year_str]

        logger.info(f"本地无 {year} 年节假日数据，尝试从网络获取...")
        holidays = self._fetch_holidays_from_network(year)

        if holidays:
            self.holidays[year_str] = holidays
            self._save_holidays()
            logger.info(f"已获取并保存 {year} 年节假日: {len(holidays)} 天")
            return holidays

        logger.warning(f"未能获取 {year} 年节假日数据")
        return []

    def is_holiday(self, date: datetime) -> bool:
        """判断指定日期是否为节假日"""
        date_str = date.strftime('%Y-%m-%d')
        year = date.year
        holidays = self.get_holidays(year)
        return date_str in holidays

    def is_trading_day(self, date: datetime) -> bool:
        """判断指定日期是否为交易日"""
        if date.weekday() >= 5:
            return False
        return not self.is_holiday(date)

    def update_holidays(self, year: int, holidays: List[str]):
        """手动更新指定年份的节假日"""
        if not holidays:
            logger.warning(f"更新 {year} 年节假日数据为空，跳过")
            return

        self.holidays[str(year)] = holidays
        self._save_holidays()
        logger.info(f"手动更新 {year} 年节假日: {len(holidays)} 天")

    def refresh_all(self):
        """刷新所有年份的节假日数据"""
        years = list(self.holidays.keys())
        if not years:
            current_year = datetime.now().year
            years = [str(y) for y in range(current_year - 1, current_year + 3)]

        for year_str in years:
            year = int(year_str)
            logger.info(f"刷新 {year} 年节假日数据...")
            holidays = self._fetch_holidays_from_network(year)
            if holidays:
                self.holidays[year_str] = holidays

        self._save_holidays()
        logger.info("节假日数据刷新完成")


# 创建全局单例
holiday_fetcher = HolidayFetcher()