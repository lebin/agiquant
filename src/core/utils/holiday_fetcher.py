#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/utils/holiday_fetcher.py
"""
节假日管理器
优先从本地 holidays.json 读取，若无当年数据则从网络获取并更新
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from core.utils.logger import logger


class HolidayFetcher:
    """节假日管理器"""

    def __init__(self, holidays_file: str = "data/holidays.json"):
        self.holidays_file = Path(holidays_file)
        self.holidays: Dict[str, List[str]] = {}
        self._ensure_file_exists()
        self._load_holidays()

    def _ensure_file_exists(self):
        """确保 holidays.json 文件存在，若不存在则创建空文件"""
        if not self.holidays_file.exists():
            self.holidays_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.holidays_file, 'w', encoding='utf-8') as f:
                json.dump({}, f, indent=2, ensure_ascii=False)
            logger.info(f"创建 holidays.json: {self.holidays_file}")

    def _load_holidays(self):
        """加载节假日数据"""
        try:
            with open(self.holidays_file, 'r', encoding='utf-8') as f:
                self.holidays = json.load(f)
            logger.debug(f"加载节假日数据: {len(self.holidays)} 年")
        except Exception as e:
            logger.error(f"加载节假日数据失败: {e}")
            self.holidays = {}

    def _save_holidays(self):
        """保存节假日数据"""
        try:
            with open(self.holidays_file, 'w', encoding='utf-8') as f:
                json.dump(self.holidays, f, indent=2, ensure_ascii=False)
            logger.debug(f"节假日数据已保存")
        except Exception as e:
            logger.error(f"保存节假日数据失败: {e}")

    def _fetch_holidays_from_network(self, year: int) -> List[str]:
        """
        从网络获取指定年份的节假日
        优先使用 tushare，若不可用则返回空列表
        """
        holidays = []

        # 尝试使用 tushare
        try:
            import tushare as ts
            try:
                pro = ts.pro_api()
                df = pro.trade_cal(exchange='SSE', start_date=f'{year}0101', end_date=f'{year}1231')
                if df is not None and not df.empty:
                    holidays = df[df['is_open'] == 0]['cal_date'].tolist()
                    logger.info(f"从 Tushare 获取到 {year} 年 {len(holidays)} 个节假日")
                    return holidays
            except Exception as e:
                logger.debug(f"Tushare 获取节假日失败: {e}")
        except ImportError:
            logger.debug("Tushare 未安装，无法从网络获取节假日")

        logger.warning(f"无法从网络获取 {year} 年节假日数据，请手动维护 holidays.json")
        return []

    def get_holidays(self, year: int) -> List[str]:
        """
        获取指定年份的节假日
        优先从本地获取，若无则从网络获取并更新
        """
        year_str = str(year)

        # 1. 检查本地是否已有该年数据
        if year_str in self.holidays:
            logger.debug(f"从本地获取 {year} 年节假日: {len(self.holidays[year_str])} 天")
            return self.holidays[year_str]

        # 2. 本地无数据，从网络获取
        logger.info(f"本地无 {year} 年节假日数据，尝试从网络获取...")
        holidays = self._fetch_holidays_from_network(year)

        if holidays:
            # 更新本地缓存并保存
            self.holidays[year_str] = holidays
            self._save_holidays()
            logger.info(f"已获取并保存 {year} 年节假日: {len(holidays)} 天")
            return holidays

        # 3. 获取失败，返回空列表
        logger.warning(f"未能获取 {year} 年节假日数据，请手动维护 {self.holidays_file}")
        return []

    def is_holiday(self, date: datetime) -> bool:
        """判断指定日期是否为节假日"""
        date_str = date.strftime('%Y-%m-%d')
        year = date.year
        holidays = self.get_holidays(year)
        return date_str in holidays

    def is_trading_day(self, date: datetime) -> bool:
        """判断指定日期是否为交易日"""
        # 周末判断（周六=5，周日=6）
        if date.weekday() >= 5:
            return False
        return not self.is_holiday(date)

    def update_holidays(self, year: int, holidays: List[str]):
        """
        手动更新指定年份的节假日
        用于用户手动维护或外部数据导入
        """
        if not holidays:
            logger.warning(f"更新 {year} 年节假日数据为空，跳过")
            return

        self.holidays[str(year)] = holidays
        self._save_holidays()
        logger.info(f"手动更新 {year} 年节假日: {len(holidays)} 天")

    def refresh_all(self):
        """刷新所有年份的节假日数据（从网络重新获取）"""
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
            else:
                logger.warning(f"刷新 {year} 年节假日数据失败，保留原有数据")

        self._save_holidays()
        logger.info("节假日数据刷新完成")


# 创建全局单例
holiday_fetcher = HolidayFetcher()