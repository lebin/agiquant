#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/enums/trade_type.py

"""
交易类型枚举

对应 Java: cn.agiquant.core.enums.TradeType

用于标识交易的开平仓方向和今仓标记：
- O (Open): 开仓
- C (Close): 平仓（含平今标识 CLOSETODAY）
"""

from enum import Enum
from dataclasses import dataclass


@dataclass(frozen=True)
class _TradeTypeData:
    name_en: str
    name_cn: str
    upper_name: str
    today_flag_name: str


class TradeType(Enum):
    """交易类型枚举"""

    OPEN = _TradeTypeData("Open", "开仓", "OPEN", "OPEN")
    CLOSE = _TradeTypeData("Close", "平仓", "CLOSE", "CLOSETODAY")

    @property
    def name_en(self):
        return self.value.name_en

    @property
    def name_cn(self):
        return self.value.name_cn

    @property
    def upper_name(self):
        return self.value.upper_name

    @property
    def today_flag_name(self):
        return self.value.today_flag_name
