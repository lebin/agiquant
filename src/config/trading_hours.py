#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/trading_hours.py

from datetime import datetime, time
from typing import Dict, List, Tuple
import json
from pathlib import Path
from src.core.utils.logger import logger


class TradingHours:
    """交易时段管理"""

    HOLIDAYS_FILE = Path("data/holidays.json")

    # 各市场交易时段配置
    MARKETS = {
        "SH": {
            "name": "上交所",
            "sessions": [("09:30", "11:30"), ("13:00", "15:00")],
            "timezone": "Asia/Shanghai"
        },
        "SZ": {
            "name": "深交所",
            "sessions": [("09:30", "11:30"), ("13:00", "15:00")],
            "timezone": "Asia/Shanghai"
        },
        "BJ": {
            "name": "北交所",
            "sessions": [("09:30", "11:30"), ("13:00", "15:00")],
            "timezone": "Asia/Shanghai"
        },
        "HK": {
            "name": "港交所",
            "sessions": [("09:30", "12:00"), ("13:00", "16:00")],
            "timezone": "Asia/Hong_Kong"
        },
        "SHFE": {
            "name": "上期所",
            "sessions": [("09:00", "10:15"), ("10:30", "11:30"),
                         ("13:30", "15:00"), ("21:00", "23:00")],
            "timezone": "Asia/Shanghai"
        },
        "DCE": {
            "name": "大商所",
            "sessions": [("09:00", "10:15"), ("10:30", "11:30"),
                         ("13:30", "15:00"), ("21:00", "23:00")],
            "timezone": "Asia/Shanghai"
        },
        "CZCE": {
            "name": "郑商所",
            "sessions": [("09:00", "10:15"), ("10:30", "11:30"),
                         ("13:30", "15:00"), ("21:00", "23:00")],
            "timezone": "Asia/Shanghai"
        },
        "CFFEX": {
            "name": "中金所",
            "sessions": [("09:30", "11:30"), ("13:00", "15:00")],
            "timezone": "Asia/Shanghai"
        }
    }

    @classmethod
    def load_holidays(cls) -> List[str]:
        """加载节假日配置"""
        if cls.HOLIDAYS_FILE.exists():
            try:
                with open(cls.HOLIDAYS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get(str(datetime.now().year), [])
            except Exception as e:
                logger.error(f"加载节假日失败: {e}")
        return []

    @classmethod
    def get_market_config(cls, symbol: str) -> Dict:
        """获取市场配置"""
        if '.' not in symbol:
            return cls.MARKETS.get("SH", {})
        exchange = symbol.split('.')[1]
        return cls.MARKETS.get(exchange, {})

    @classmethod
    def is_trading_time(cls, symbol: str) -> bool:
        """判断是否在交易时间"""
        # 1. 检查节假日
        holidays = cls.load_holidays()
        today = datetime.now().strftime("%Y-%m-%d")
        if today in holidays:
            return False

        # 2. 检查具体时段
        config = cls.get_market_config(symbol)
        sessions = config.get("sessions", [])
        current_time = datetime.now().time()

        for start_str, end_str in sessions:
            start = time.fromisoformat(start_str)
            end = time.fromisoformat(end_str)
            if start <= current_time <= end:
                return True
        return False

    @classmethod
    def is_trading_day(cls, date: datetime) -> bool:
        """判断是否为交易日"""
        date_str = date.strftime("%Y-%m-%d")
        holidays = cls.load_holidays()
        if date_str in holidays:
            return False
        if date.weekday() >= 5:
            return False
        return True