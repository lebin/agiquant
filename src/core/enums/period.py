#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/enums/period.py

"""
K线周期枚举

对应 Java: cn.agiquant.core.enums.Period

字段说明：
- name_en: 英文名
- name_cn: 中文名
- type_code: 短整型编码（与 tqsdk 等数据源兼容）
"""

from enum import Enum
from dataclasses import dataclass


@dataclass(frozen=True)
class _PeriodData:
    name_en: str
    name_cn: str
    type_code: int


class Period(Enum):
    """K线周期枚举"""

    DAY = _PeriodData("day", "日", 101)
    WEEK = _PeriodData("week", "周", 102)
    MONTH = _PeriodData("month", "月", 103)
    HOUR_1 = _PeriodData("1hour", "1小时", 60)
    MINUTE_15 = _PeriodData("15minute", "15分钟", 15)
    MINUTE_5 = _PeriodData("5minute", "5分钟", 5)

    @property
    def name_en(self):
        return self.value.name_en

    @property
    def name_cn(self):
        return self.value.name_cn

    @property
    def type_code(self):
        return self.value.type_code
