#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/trading_hours.py

"""
交易时段管理

功能：
1. 定义各市场的交易时段（股票、期货）
2. 判断当前是否在交易时间内
3. 加载节假日数据，判断是否为交易日

设计原则：
- 不依赖任何第三方数据源 SDK
- 仅使用 Python 标准库和 JSON 文件
- 遵循《本地K线数据使用规范》
"""

import json
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from src.config.settings import settings
from src.core.utils.logger import logger


class TradingHours:
    """
    交易时段管理类

    支持的市场：
    - 上交所（SH）：09:30-11:30, 13:00-15:00
    - 深交所（SZ）：09:30-11:30, 13:00-15:00
    - 北交所（BJ）：09:30-11:30, 13:00-15:00
    - 上期所（SHFE）：09:00-10:15, 10:30-11:30, 13:30-15:00, 21:00-23:00
    - 大商所（DCE）：09:00-10:15, 10:30-11:30, 13:30-15:00, 21:00-23:00
    - 郑商所（CZCE）：09:00-10:15, 10:30-11:30, 13:30-15:00, 21:00-23:00
    - 中金所（CFFEX）：09:30-11:30, 13:00-15:00
    - 能源中心（INE）：09:00-10:15, 10:30-11:30, 13:30-15:00, 21:00-24:00, 00:00-02:30
    - 广期所（GFEX）：09:00-10:15, 10:30-11:30, 13:30-15:00, 21:00-23:00

    注意：夜盘时段跨越午夜，时间比较需要特殊处理。
          '21:00-24:00' 和 '00:00-02:30' 属于同一个交易日的夜盘连续交易。
    """

    # 节假日数据文件路径（遵循《本地K线数据使用规范》）
    HOLIDAYS_FILE = Path(settings.DATA_ROOT).expanduser() / "holidays.json"

    # ==================== 各市场交易时段配置 ====================
    MARKETS: Dict[str, Dict] = {
        # ===== 股票市场 =====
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

        # ===== 期货市场 =====
        "SHFE": {
            "name": "上期所",
            "sessions": [
                ("09:00", "10:15"),
                ("10:30", "11:30"),
                ("13:30", "15:00"),
                ("21:00", "23:00")
            ],
            "timezone": "Asia/Shanghai"
        },
        "DCE": {
            "name": "大商所",
            "sessions": [
                ("09:00", "10:15"),
                ("10:30", "11:30"),
                ("13:30", "15:00"),
                ("21:00", "23:00")
            ],
            "timezone": "Asia/Shanghai"
        },
        "CZCE": {
            "name": "郑商所",
            "sessions": [
                ("09:00", "10:15"),
                ("10:30", "11:30"),
                ("13:30", "15:00"),
                ("21:00", "23:00")
            ],
            "timezone": "Asia/Shanghai"
        },
        "CFFEX": {
            "name": "中金所",
            "sessions": [("09:30", "11:30"), ("13:00", "15:00")],
            "timezone": "Asia/Shanghai"
        },
        # ★ 能源中心：夜盘交易至次日凌晨 02:30
        # 适用品种：原油（sc）、低硫燃料油（lu）、20号胶（nr）、国际铜（bc）
        "INE": {
            "name": "上海国际能源交易中心",
            "sessions": [
                ("09:00", "10:15"),
                ("10:30", "11:30"),
                ("13:30", "15:00"),
                ("21:00", "24:00"),    # 夜盘上半段：21:00-24:00
                ("00:00", "02:30")     # 夜盘下半段：00:00-02:30（次日凌晨）
            ],
            "timezone": "Asia/Shanghai"
        },
        "GFEX": {
            "name": "广州期货交易所",
            "sessions": [
                ("09:00", "10:15"),
                ("10:30", "11:30"),
                ("13:30", "15:00"),
                ("21:00", "23:00")
            ],
            "timezone": "Asia/Shanghai"
        }
    }

    @classmethod
    def load_holidays(cls) -> List[str]:
        """
        加载节假日数据

        返回：当前年份的节假日列表（YYYY-MM-DD 格式）
        """
        if not cls.HOLIDAYS_FILE.exists():
            logger.warning(f"节假日文件不存在: {cls.HOLIDAYS_FILE}")
            return []

        try:
            with open(cls.HOLIDAYS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get(str(datetime.now().year), [])
        except Exception as e:
            logger.error(f"加载节假日失败: {e}")
            return []

    @classmethod
    def get_market_config(cls, symbol: str) -> Dict:
        """
        根据品种代码获取市场配置

        Args:
            symbol: 品种代码（如 'rb2401.SHFE', '000001.SZ', 'sc2501.INE'）

        Returns:
            市场配置字典，包含市场名称、交易时段、时区等
        """
        if '.' not in symbol:
            return cls.MARKETS.get("SH", {})
        exchange = symbol.split('.')[1].upper()
        return cls.MARKETS.get(exchange, {})

    @classmethod
    def is_trading_time(cls, symbol: str) -> bool:
        """
        判断指定品种当前是否在交易时间内

        检查逻辑：
        1. 首先检查是否为节假日（holidays.json）
        2. 然后检查当前时间是否在交易时段内

        特殊处理：
        - 能源中心（INE）夜盘跨午夜（21:00-02:30），需要特殊判断

        Args:
            symbol: 品种代码

        Returns:
            True: 在交易时间内
            False: 不在交易时间内
        """
        # 1. 检查节假日
        holidays = cls.load_holidays()
        today = datetime.now().strftime("%Y-%m-%d")
        if today in holidays:
            return False

        # 2. 获取市场配置
        config = cls.get_market_config(symbol)
        sessions = config.get("sessions", [])
        current_time = datetime.now().time()

        # 3. 检查是否在交易时段内
        for start_str, end_str in sessions:
            try:
                start = time.fromisoformat(start_str)
                end = time.fromisoformat(end_str)

                # ★ 特殊处理：跨午夜时段（21:00-24:00 和 00:00-02:30）
                if start_str == "21:00" and end_str == "24:00":
                    if start <= current_time <= time(23, 59, 59):
                        return True
                    continue

                if start_str == "00:00" and end_str == "02:30":
                    if time(0, 0) <= current_time <= end:
                        return True
                    continue

                # 普通时段判断
                if start <= current_time <= end:
                    return True

            except ValueError:
                continue

        return False

    @classmethod
    def is_trading_day(cls, date: datetime) -> bool:
        """
        判断指定日期是否为交易日

        检查逻辑：
        1. 周末（周六、周日）为非交易日
        2. 节假日（holidays.json）为非交易日

        Args:
            date: 要检查的日期

        Returns:
            True: 是交易日
            False: 不是交易日
        """
        date_str = date.strftime("%Y-%m-%d")
        holidays = cls.load_holidays()

        if date.weekday() >= 5:
            return False
        if date_str in holidays:
            return False
        return True

    @classmethod
    def get_next_trading_day(cls, date: datetime) -> datetime:
        """获取下一个交易日"""
        next_date = date + timedelta(days=1)
        while not cls.is_trading_day(next_date):
            next_date += timedelta(days=1)
        return next_date

    @classmethod
    def get_trading_sessions(cls, symbol: str) -> List[tuple]:
        """获取指定品种的所有交易时段"""
        config = cls.get_market_config(symbol)
        return config.get("sessions", [])

    @classmethod
    def get_market_name(cls, symbol: str) -> str:
        """获取指定品种的市场名称"""
        config = cls.get_market_config(symbol)
        return config.get("name", "未知市场")