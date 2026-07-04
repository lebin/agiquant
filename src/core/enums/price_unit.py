#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/enums/price_unit.py

"""
报价单位枚举

对应 Java: cn.agiquant.core.enums.PriceUnit

用于标识期货品种的报价单位，与 TradeUnit 配合使用。
"""

from enum import Enum


class PriceUnit(Enum):
    """报价单位枚举"""

    B = "元/桶"          # barrel
    D = "元/点"          # dot (股指)
    G = "元/克"          # gram
    KG = "元/千克"       # kilogram
    KJ = "元/500千克"    # 500 kilogram (鸡蛋等)
    TON = "元/吨"        # ton
    CM = "元/立方米"     # cubic meter
    SHEET = "元/张"      # sheet
    P = "元/指数点"      # index point (股指期货)
    S = "元/股(份)"      # share (股票)
    BY = "元/百元面值"   # bond yield

    @property
    def name_cn(self):
        return self.value
