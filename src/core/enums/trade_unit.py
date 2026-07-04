#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/enums/trade_unit.py

"""
交易单位枚举

对应 Java: cn.agiquant.core.enums.TradeUnit

每种交易单位关联一个价格单位（PriceUnit）和每手数量，用于：
- 成交金额计算: 成交量 × 均价 × 交易单位
- 持仓市值计算: 持仓量 × 均价 × 交易单位
"""

from enum import Enum
from dataclasses import dataclass


@dataclass(frozen=True)
class _TradeUnitData:
    label: str
    quantity: int
    price_unit_name: str


class TradeUnit(Enum):
    """交易单位枚举 — 每手数量"""

    TON1 = _TradeUnitData("1吨/手", 1, "TON")
    TON3 = _TradeUnitData("3吨/手", 3, "TON")
    TON5 = _TradeUnitData("5吨/手", 5, "TON")
    TON10 = _TradeUnitData("10吨/手", 10, "TON")
    TON15 = _TradeUnitData("15吨/手", 15, "TON")
    TON16 = _TradeUnitData("16吨/手", 16, "TON")
    TON20 = _TradeUnitData("20吨/手", 20, "TON")
    TON30 = _TradeUnitData("30吨/手", 30, "TON")
    TON40 = _TradeUnitData("40吨/手", 40, "TON")
    TON50 = _TradeUnitData("50吨/手", 50, "TON")
    TON60 = _TradeUnitData("60吨/手", 60, "TON")
    TON100 = _TradeUnitData("100吨/手", 100, "TON")
    KJ10 = _TradeUnitData("10千斤/手", 10, "KJ")
    KG15 = _TradeUnitData("15千克/手", 15, "KG")
    G1000 = _TradeUnitData("1000克/手", 1000, "G")
    B1000 = _TradeUnitData("1000桶/手", 1000, "B")
    CM10 = _TradeUnitData("10立方米/手", 10, "CM")
    CM90 = _TradeUnitData("90立方米/手", 90, "CM")
    SHEET500 = _TradeUnitData("500张/手", 500, "SHEET")
    P50 = _TradeUnitData("50元/指数点", 50, "P")
    P200 = _TradeUnitData("200元/指数点", 200, "P")
    P300 = _TradeUnitData("300元/指数点", 300, "P")
    BY10000 = _TradeUnitData("100万元面值/手", 10000, "BY")
    BY20000 = _TradeUnitData("200万元面值/手", 20000, "BY")
    S100 = _TradeUnitData("100股(份)/手", 100, "S")

    @property
    def label(self):
        return self.value.label

    @property
    def quantity(self):
        return self.value.quantity

    @property
    def price_unit_name(self):
        return self.value.price_unit_name
