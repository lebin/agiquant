#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/utils/constants.py
from enum import Enum

class MarketType(str, Enum):
    STOCK = "stock"
    FUTURES = "futures"
    FUND = "fund"
    INDEX = "index"
    OPTION = "option"

class DataSourceType(str, Enum):
    TQSDK = "tqsdk"
    XTQUANT = "xtquant"
    MYQUANT = "myquant"
    JOINQUANT = "joinquant"
    RICEQUANT = "ricequant"
    TUSHARE = "tushare"
    TICKFLOW = "tickflow"
    TIGER = "tiger"
    FUTU = "futu"
    IB = "ib"
    CTP = "ctp"
    OES = "oes"

# 默认策略参数
DEFAULT_STRATEGY_PARAMS = {
    "stop_loss": 3,
    "pyramid_step": 5,
    "max_pyramid": 4,
    "risk_per_trade": 0.05,
    "gap_threshold": 3,
    "volume_ratio": 1.5
}

# 交易时间常量
TRADING_HOURS = {
    "morning_start": "09:30",
    "morning_end": "11:30",
    "afternoon_start": "13:00",
    "afternoon_end": "15:00",
    "night_start": "21:00",
    "night_end": "23:00"
}