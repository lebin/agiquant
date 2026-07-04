#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/enums/sec_type.py

"""
证券类型枚举

对应 Java: cn.agiquant.core.enums.SecType

| 枚举值 | 中文  | 英文       | 说明        |
|--------|-------|------------|-------------|
| f      | 期货  | future     | 期货合约     |
| s      | 股票  | stock      | A股         |
| d      | 基金  | fund       | ETF/LOF     |
| i      | 指数  | index      | 股票指数     |
| t      | 模板  | template   | 期货品种模板 |
| o      | 期权  | option     | 预留，暂未实现 |
"""

from enum import Enum
from dataclasses import dataclass


@dataclass(frozen=True)
class _SecTypeData:
    code: str
    name_cn: str
    name_en: str


class SecType(Enum):
    """证券类型枚举"""

    TEMPLATE = _SecTypeData("t", "期货模板", "template")
    FUTURE = _SecTypeData("f", "期货", "future")
    STOCK = _SecTypeData("s", "股票", "stock")
    FUND = _SecTypeData("d", "基金", "fund")
    INDEX = _SecTypeData("i", "指数", "index")
    OPTION = _SecTypeData("o", "期权", "option")

    @property
    def code(self):
        return self.value.code

    @property
    def name_cn(self):
        return self.value.name_cn

    @property
    def name_en(self):
        return self.value.name_en

    @classmethod
    def from_code(cls, code: str):
        """根据单字符代码查找"""
        for e in cls:
            if e.code == code:
                return e
        return None

    @classmethod
    def from_en_name(cls, name_en: str):
        """根据英文名查找"""
        for e in cls:
            if e.name_en == name_en:
                return e
        return None
