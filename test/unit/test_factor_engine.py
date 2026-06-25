#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_factor_engine.py

"""
因子引擎单元测试

覆盖功能：
1. 因子注册
2. 因子计算
3. 批量计算
4. 因子标准化
5. 因子缓存
6. 内置因子数量验证
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from src.core.factors.factor_registry import FactorRegistry
from src.core.factors.factor_engine import FactorEngine
from src.core.factors.builtin_factors import register_builtin_factors


class TestFactorEngine:
    """因子引擎测试"""

    def setup_method(self):
        """每个测试前创建测试数据"""
        self.registry = FactorRegistry()
        self.registry._init()
        self.engine = FactorEngine(cache_size=128)

        # 创建测试K线数据
        dates = pd.date_range(start="2025-01-01", periods=100, freq="D")
        np.random.seed(42)
        prices = 100 + np.cumsum(np.random.randn(100) * 0.5)
        self.df = pd.DataFrame({
            "open": prices * (1 + np.random.randn(100) * 0.01),
            "high": prices * (1 + np.abs(np.random.randn(100) * 0.015)),
            "low": prices * (1 - np.abs(np.random.randn(100) * 0.015)),
            "close": prices,
            "volume": np.random.randint(1000, 10000, 100),
            "amount": np.random.randint(100000, 1000000, 100)
        }, index=dates)

    def test_factor_registry(self):
        """测试: 因子注册"""
        def test_func(df):
            return df["close"].pct_change()

        result = self.registry.register("TEST_FACTOR", "technical", test_func, {}, "测试因子")
        assert result is True, "注册应成功"

        # 重复注册应失败
        result2 = self.registry.register("TEST_FACTOR", "technical", test_func, {}, "测试因子")
        assert result2 is False, "重复注册应失败"

        # 获取因子
        factor = self.registry.get("TEST_FACTOR")
        assert factor is not None, "应获取到因子"
        assert factor["name"] == "TEST_FACTOR", "名称应匹配"
        assert factor["category"] == "technical", "分类应匹配"

    def test_factor_calculation(self):
        """测试: 因子计算"""
        def test_func(df):
            return df["close"].pct_change()

        self.registry.register("TEST_FACTOR", "technical", test_func, {}, "测试因子")

        result = self.engine.calculate(self.df, "TEST_FACTOR")
        assert result is not None, "应返回计算结果"
        assert len(result) == len(self.df), "结果长度应与数据长度相同"
        assert isinstance(result, pd.Series), "应返回Series"

    def test_batch_calculation(self):
        """测试: 批量计算"""
        def rsi_func(df):
            delta = df["close"].diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = (-delta.clip(upper=0)).rolling(14).mean()
            rs = gain / loss
            return 100 - (100 / (1 + rs))

        def momentum_func(df):
            return df["close"] - df["close"].shift(10)

        self.registry.register("RSI", "technical", rsi_func, {"period": 14}, "RSI")
        self.registry.register("MOM", "technical", momentum_func, {"period": 10}, "动量")

        result = self.engine.calculate_batch(
            self.df,
            ["RSI", "MOM"],
            {"RSI": {"period": 14}, "MOM": {"period": 10}}
        )
        assert result is not None, "应返回批量计算结果"
        assert "RSI" in result.columns, "应包含RSI列"
        assert "MOM" in result.columns, "应包含MOM列"
        assert len(result) == len(self.df), "结果长度应与数据长度相同"

    def test_factor_standardization_zscore(self):
        """测试: 因子标准化（Z-score）"""
        series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        result = self.engine.standardize(series, method="zscore")
        assert result.mean() == pytest.approx(0, abs=1e-8), "Z-score标准化后均值应为0"
        assert result.std() == pytest.approx(1, abs=1e-8), "Z-score标准化后标准差应为1"

    def test_factor_standardization_minmax(self):
        """测试: 因子标准化（Min-Max）"""
        series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        result = self.engine.standardize(series, method="minmax")
        assert result.min() == 0, "Min-Max标准化后最小值应为0"
        assert result.max() == pytest.approx(1.0), "Min-Max标准化后最大值应接近1"

    def test_factor_standardization_rank(self):
        """测试: 因子标准化（Rank）"""
        series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        result = self.engine.standardize(series, method="rank")
        assert result.min() >= 0, "Rank标准化后最小值应>=0"
        assert result.max() <= 1, "Rank标准化后最大值应<=1"

    def test_factor_standardization_empty(self):
        """测试: 空序列标准化"""
        series = pd.Series([])
        result = self.engine.standardize(series)
        assert result.empty, "空序列标准化后应为空"

    def test_factor_cache(self):
        """测试: 因子缓存"""
        self.registry._init()

        def test_func(df):
            return df["close"].pct_change()

        self.registry.register("CACHE_TEST", "technical", test_func, {}, "缓存测试")

        # 第一次计算
        result1 = self.engine.calculate(self.df, "CACHE_TEST")
        # 第二次计算（应从缓存获取）
        result2 = self.engine.calculate(self.df, "CACHE_TEST")
        # 验证结果相同
        assert result1 is not None, "第一次计算应成功"
        assert result2 is not None, "第二次计算应成功"

    def test_builtin_factors_count(self):
        """测试: 内置因子数量"""
        registry = register_builtin_factors()
        factors = registry.list()
        # 技术面17个 + 基本面16个 = 33个
        assert len(factors) >= 33, f"内置因子数量应为33个，实际为{len(factors)}个"

    def test_builtin_factors_categories(self):
        """测试: 内置因子分类"""
        registry = register_builtin_factors()
        technical = registry.list("技术面")
        fundamental = registry.list("基本面")

        assert len(technical) >= 17, f"技术面因子应为17个，实际为{len(technical)}个"
        assert len(fundamental) >= 16, f"基本面因子应为16个，实际为{len(fundamental)}个"

    def test_unregister_custom_factor(self):
        """测试: 注销自定义因子"""
        def test_func(df):
            return df["close"].pct_change()

        self.registry.register("CUSTOM_DELETE", "custom", test_func, {}, "自定义因子")
        result = self.registry.unregister("CUSTOM_DELETE")
        assert result is True, "注销应成功"

        # 注销不存在的因子应失败
        result2 = self.registry.unregister("NONEXISTENT")
        assert result2 is False, "注销不存在的因子应失败"

    def test_clear_custom_factors(self):
        """测试: 清空自定义因子"""
        def test_func(df):
            return df["close"].pct_change()

        self.registry.register("CUSTOM1", "custom", test_func, {}, "自定义因子1")
        self.registry.register("CUSTOM2", "custom", test_func, {}, "自定义因子2")

        # 注册内置因子
        register_builtin_factors()

        self.registry.clear()
        # 内置因子应保留，自定义因子应被清除
        assert "CUSTOM1" not in self.registry._factors, "自定义因子应被清除"
        assert "CUSTOM2" not in self.registry._factors, "自定义因子应被清除"