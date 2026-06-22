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