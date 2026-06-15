#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/utils/holiday_fetcher.py
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict

class HolidayFetcher:
    """节假日管理器"""
    
    def __init__(self, holidays_file="data/holidays.json"):
        self.holidays_file = Path(holidays_file)
        self.holidays = self._load_holidays()
        
    def _load_holidays(self) -> Dict:
        """加载节假日数据"""
        if not self.holidays_file.exists():
            return {}
        with open(self.holidays_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_holidays(self, year: int) -> List[str]:
        """获取指定年份的节假日"""
        return self.holidays.get(str(year), [])
    
    def is_holiday(self, date: datetime) -> bool:
        """判断是否为节假日"""
        date_str = date.strftime('%Y-%m-%d')
        year = date.year
        return date_str in self.get_holidays(year)
    
    def update_holidays(self, year: int, holidays: List[str]):
        """更新节假日"""
        self.holidays[str(year)] = holidays
        with open(self.holidays_file, 'w', encoding='utf-8') as f:
            json.dump(self.holidays, f, indent=2, ensure_ascii=False)