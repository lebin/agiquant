#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/risk/market_isolation_engine.py

"""
宏观市场隔离矩阵

基于《自进化分仓风控交易系统》白皮书V9.5。

核心规则：
1. 物理独立账号：每个市场使用独立的broker账号
2. 禁止跨市场补仓：期货亏损不能用A股资金补仓
3. 子计划市场绑定：子计划只能交易被分配市场的品种
"""

from enum import Enum
from typing import Dict, Optional, Set
import re

from src.core.utils.logger import logger


class MarketType(str, Enum):
    """市场类型"""
    FUTURES = "futures"              # 期货（国内）
    A_STOCK = "a_stock"              # A股
    US_STOCK = "us_stock"            # 美股
    HK_STOCK = "hk_stock"            # 港股
    FOREIGN_FUTURES = "foreign_futures"  # 外盘期货
    CRYPTO = "crypto"                # 加密货币
    INDEX = "index"                  # 指数
    UNKNOWN = "unknown"


class CrossMarketViolationError(Exception):
    """跨市场违规异常"""
    pass


class MarketIsolationEngine:
    """宏观市场隔离矩阵

    核心规则：
    1. 物理独立账号：每个市场使用独立的broker账号
    2. 禁止跨市场补仓：期货亏损不能用A股资金补仓
    3. 子计划市场绑定：子计划只能交易被分配市场的品种

    使用示例：
        engine = MarketIsolationEngine()
        market = engine.get_market_for_symbol("jm2609")
        # market = MarketType.FUTURES

        engine.validate_cross_market(MarketType.FUTURES, MarketType.A_STOCK)
        # 抛出 CrossMarketViolationError
    """

    # 期货交易所代码
    FUTURES_EXCHANGES = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}

    # 美股代码前缀
    US_STOCK_PREFIXES = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META"}

    # 港股代码特征
    HK_STOCK_PATTERN = re.compile(r'^\d{4,5}\.HK$')

    def get_market_for_symbol(self, symbol: str) -> MarketType:
        """根据品种代码判断所属市场

        Args:
            symbol: 品种代码

        Returns:
            市场类型
        """
        symbol_upper = symbol.upper()

        # 指数
        if symbol_upper.startswith('ZS_'):
            return MarketType.INDEX

        # 期货：字母+数字格式（如 jm2609, RB2610, IF2609）
        if re.match(r'^[A-Z]+\d+$', symbol_upper):
            return MarketType.FUTURES

        # 股票：6位数字
        if re.match(r'^\d{6}$', symbol_upper):
            return MarketType.A_STOCK

        # 美股
        if symbol_upper in self.US_STOCK_PREFIXES:
            return MarketType.US_STOCK

        # 港股
        if self.HK_STOCK_PATTERN.match(symbol_upper):
            return MarketType.HK_STOCK

        return MarketType.UNKNOWN

    def get_market_for_exchange(self, exchange: str) -> MarketType:
        """根据交易所代码判断市场类型"""
        exchange_upper = exchange.upper()
        if exchange_upper in self.FUTURES_EXCHANGES:
            return MarketType.FUTURES
        if exchange_upper in ("SSE", "SZSE", "BSE"):
            return MarketType.A_STOCK
        if exchange_upper == "IDX":
            return MarketType.INDEX
        return MarketType.UNKNOWN

    def validate_cross_market(
        self, source_market: MarketType, target_market: MarketType
    ) -> bool:
        """验证是否允许跨市场操作

        规则：始终禁止跨市场操作

        Args:
            source_market: 源市场
            target_market: 目标市场

        Returns:
            True（如果允许）

        Raises:
            CrossMarketViolationError: 跨市场违规
        """
        if source_market != target_market:
            raise CrossMarketViolationError(
                f"禁止跨市场补仓: {source_market.value} → {target_market.value}"
            )
        return True

    def validate_account_market(
        self, account_markets: Set[str], symbol: str
    ) -> bool:
        """验证账号是否有权交易该品种所属市场

        Args:
            account_markets: 账号允许的市场集合
            symbol: 品种代码

        Returns:
            是否允许
        """
        if not account_markets:
            return True  # 未设置限制，允许所有

        market = self.get_market_for_symbol(symbol)
        return market.value in account_markets

    def get_all_markets(self):
        """获取所有市场类型"""
        return list(MarketType)
