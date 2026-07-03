#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/constants.py

"""
常量定义

包含：
1. MarketType: 市场类型枚举
2. DataSourceType: 数据源类型枚举
3. DEFAULT_STRATEGY_PARAMS: 默认策略参数
4. TRADING_HOURS: 默认交易时段

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 Enum 确保类型安全
"""

from enum import Enum


class MarketType(str, Enum):
    """市场类型枚举"""
    STOCK = "stock"        # 股票
    FUTURES = "futures"    # 期货
    FUND = "fund"          # 基金
    INDEX = "index"        # 指数
    OPTION = "option"      # 期权


class DataSourceType(str, Enum):
    """数据源类型枚举"""
    TQSDK = "tqsdk"              # 天勤量化
    XTQUANT = "xtquant"          # miniQMT
    MYQUANT = "myquant"          # 掘金量化 (gm token)
    JOINQUANT = "joinquant"      # JoinQuant
    RICEQUANT = "ricequant"      # RiceQuant
    TUSHARE = "tushare"          # Tushare
    TICKFLOW = "tickflow"        # TickFlow
    TIGER = "tiger"              # 老虎证券
    FUTU = "futu"                # 富途证券
    IB = "ib"                    # 盈透证券
    CTP = "ctp"                  # CTP
    OES = "oes"                  # 宽睿OES
    BUILTIN = "builtin"          # 内置数据源

class Frequency(str, Enum):
    """K线周期枚举（17种）"""
    TICK = "tick"
    MIN_1 = "1m"
    MIN_3 = "3m"
    MIN_5 = "5m"
    MIN_15 = "15m"
    MIN_30 = "30m"
    MIN_45 = "45m"
    HOUR_1 = "1h"
    HOUR_2 = "2h"
    HOUR_4 = "4h"
    HOUR_6 = "6h"
    HOUR_12 = "12h"
    DAY_1 = "1d"
    WEEK_1 = "1w"
    MONTH_1 = "1M"
    MONTH_3 = "3M"
    YEAR_1 = "1Y"

    def to_pandas_offset(self):
        """转换为 pandas 偏移量"""
        mapping = {
            "tick": "1s",
            "1m": "1min",
            "3m": "3min",
            "5m": "5min",
            "15m": "15min",
            "30m": "30min",
            "45m": "45min",
            "1h": "1h",
            "2h": "2h",
            "4h": "4h",
            "6h": "6h",
            "12h": "12h",
            "1d": "1D",
            "1w": "1W",
            "1M": "1M",
            "3M": "3M",
            "1Y": "1Y",
        }
        return mapping.get(self.value, "1D")

    def priority(self) -> int:
        """返回周期优先级（数值越大周期越长）"""
        order = [
            "tick", "1m", "3m", "5m", "15m", "30m", "45m",
            "1h", "2h", "4h", "6h", "12h",
            "1d", "1w", "1M", "3M", "1Y"
        ]
        return order.index(self.value) if self.value in order else 0

# ==================== 默认策略参数 ====================
DEFAULT_STRATEGY_PARAMS = {
    "stop_loss": 3,              # 止损点数
    "pyramid_step": 5,           # 加仓步长
    "max_pyramid": 4,            # 最大加仓次数
    "risk_per_trade": 0.05,      # 单笔风险比例
    "gap_threshold": 3,          # 缺口阈值
    "volume_ratio": 1.5,         # 成交量比例
}


# ==================== 默认交易时段 ====================
TRADING_HOURS = {
    "morning_start": "09:30",
    "morning_end": "11:30",
    "afternoon_start": "13:00",
    "afternoon_end": "15:00",
    "night_start": "21:00",
    "night_end": "23:00"
}

# ==================== 强制 IPv4 ====================
# 部分交易所 CDN/WAF 的 IPv6 地址不可达，Python 默认 IPv6 优先导致连接超时（~30s），
# 而 curl/浏览器优先 IPv4 则 <1s。强制 IPv4 解决所有 HTTP 请求的 IPv6 超时问题。
import socket as _socket

_original_getaddrinfo = _socket.getaddrinfo

def _ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _original_getaddrinfo(host, port, _socket.AF_INET, type, proto, flags)

_socket.getaddrinfo = _ipv4_getaddrinfo


# ==================== HTTP 请求 User-Agent ====================
HTTP_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)