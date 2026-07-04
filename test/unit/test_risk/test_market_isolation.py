#!/usr/bin/env python3
"""市场隔离引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pytest
from src.core.risk.market_isolation_engine import (
    MarketIsolationEngine, MarketType, CrossMarketViolationError
)


class TestMarketIsolationEngine:
    """市场隔离引擎测试"""

    def setup_method(self):
        self.engine = MarketIsolationEngine()

    def test_get_market_futures(self):
        """测试期货品种识别"""
        assert self.engine.get_market_for_symbol("jm2609") == MarketType.FUTURES
        assert self.engine.get_market_for_symbol("RB2610") == MarketType.FUTURES
        assert self.engine.get_market_for_symbol("IF2609") == MarketType.FUTURES

    def test_get_market_stock(self):
        """测试股票品种识别"""
        assert self.engine.get_market_for_symbol("000001") == MarketType.A_STOCK
        assert self.engine.get_market_for_symbol("600519") == MarketType.A_STOCK

    def test_get_market_index(self):
        """测试指数品种识别"""
        assert self.engine.get_market_for_symbol("ZS_000001") == MarketType.INDEX

    def test_validate_cross_market_allowed(self):
        """测试同市场操作允许"""
        result = self.engine.validate_cross_market(
            MarketType.FUTURES, MarketType.FUTURES
        )
        assert result is True

    def test_validate_cross_market_violation(self):
        """测试跨市场操作禁止"""
        with pytest.raises(CrossMarketViolationError):
            self.engine.validate_cross_market(
                MarketType.FUTURES, MarketType.A_STOCK
            )

    def test_validate_account_market(self):
        """测试账号市场权限验证"""
        markets = {"futures", "a_stock"}
        assert self.engine.validate_account_market(markets, "jm2609") is True
        assert self.engine.validate_account_market(markets, "000001") is True
        assert self.engine.validate_account_market(markets, "AAPL") is False

    def test_validate_account_market_no_restriction(self):
        """测试无限制时允许所有"""
        assert self.engine.validate_account_market(set(), "jm2609") is True

    def test_get_market_for_exchange(self):
        """测试交易所代码识别"""
        assert self.engine.get_market_for_exchange("SHFE") == MarketType.FUTURES
        assert self.engine.get_market_for_exchange("DCE") == MarketType.FUTURES
        assert self.engine.get_market_for_exchange("SSE") == MarketType.A_STOCK
        assert self.engine.get_market_for_exchange("IDX") == MarketType.INDEX
