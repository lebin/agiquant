#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/enums/exchange.py

"""
交易所枚举

对应 Java: cn.agiquant.core.enums.Exchange

字段说明：
- name_cn:  中文名称
- upper_name: 大写代码
- lower_name: 用于本地文件路径的小写代码
- prefix:    品种代码前缀（用于 CLI 智能补全）
"""

from enum import Enum
from dataclasses import dataclass


@dataclass(frozen=True)
class _ExchangeData:
    name_cn: str
    upper_name: str
    lower_name: str
    prefix: str


class Exchange(Enum):
    """交易所枚举"""

    SHFE = _ExchangeData("上海期货交易所", "SHFE", "shfe", "shfe")
    DCE = _ExchangeData("大连商品交易所", "DCE", "dce", "dce")
    CZCE = _ExchangeData("郑州商品交易所", "CZCE", "czce", "czce")
    CFFEX = _ExchangeData("中国金融期货交易所", "CFFEX", "cffex", "cffex")
    INE = _ExchangeData("上海国际能源交易中心", "INE", "ine", "ine")
    GFEX = _ExchangeData("广州期货交易所", "GFEX", "gfex", "gfex")
    SSE = _ExchangeData("上海证券交易所", "SSE", "sse", "sh")
    SZSE = _ExchangeData("深圳证券交易所", "SZSE", "szse", "sz")
    BSE = _ExchangeData("北京证券交易所", "BSE", "bse", "bj")
    IDX = _ExchangeData("平台指数中心", "IDX", "idx", "idx")
    NONE = _ExchangeData("未知交易所", "NONE", "none", "none")

    @property
    def name_cn(self):
        return self.value.name_cn

    @property
    def upper_name(self):
        return self.value.upper_name

    @property
    def lower_name(self):
        return self.value.lower_name

    @property
    def prefix(self):
        return self.value.prefix

    @classmethod
    def from_lower_name(cls, lower_name: str):
        """根据小写目录名查找"""
        for e in cls:
            if e.lower_name == lower_name:
                return e
        return cls.NONE

    @classmethod
    def from_upper_name(cls, upper_name: str):
        """根据大写代码查找"""
        for e in cls:
            if e.upper_name == upper_name.upper():
                return e
        return cls.NONE

    @property
    def is_future(self) -> bool:
        return self.name in FUTURE_EXCHANGE_NAMES

    @property
    def is_stock(self) -> bool:
        return self.name in STOCK_EXCHANGE_NAMES


# 期货交易所名称集合
FUTURE_EXCHANGE_NAMES = frozenset({"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"})

# 股票交易所名称集合
STOCK_EXCHANGE_NAMES = frozenset({"SSE", "SZSE", "BSE"})

# 期货交易所 lower_name 列表（用于 data_updater 等模块的循环）
FUTURE_EXCHANGE_LOWER_NAMES = ["dce", "czce", "shfe", "ine", "cffex", "gfex"]

# 股票交易所 lower_name 列表
STOCK_EXCHANGE_LOWER_NAMES = ["sse", "szse", "bse"]
