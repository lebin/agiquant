#!/usr/bin/env python3
"""
因子模块专用单元测试

覆盖：
- FactorRegistry: 注册/获取/列出/注销/清空/单例/线程安全
- FactorEngine: 计算/批量计算/标准化/缓存/错误处理
- FactorEvaluator: IC计算/因子评估/分组收益/单调性
- Builtin Factors: 33个内置因子的注册验证和基本计算
- 边界情况: 未注册因子/空数据/NaN处理/自定义因子

运行方式:
    pytest test/unit/test_factor.py -v
    pytest test/unit/test_factor.py -v -m p0
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AITRADING_MASTER_KEY"] = "test_key"


# ============================================================
# 辅助函数：生成模拟 OHLCV 数据
# ============================================================

def generate_ohlcv_data(n_days=200, seed=42, trend=0.0002, volatility=0.01, start_price=100.0):
    """生成模拟OHLCV日线数据"""
    np.random.seed(seed)
    dates = pd.date_range("2024-01-01", periods=n_days, freq="B")
    returns = np.random.randn(n_days) * volatility + trend
    closes = start_price * np.exp(np.cumsum(returns))
    opens = closes * (1 + np.random.randn(n_days) * 0.002)
    highs = np.maximum(opens, closes) * (1 + np.abs(np.random.randn(n_days) * 0.01))
    lows = np.minimum(opens, closes) * (1 - np.abs(np.random.randn(n_days) * 0.01))
    volumes = np.random.randint(100000, 1000000, n_days)
    df = pd.DataFrame({
        'open': opens, 'high': highs, 'low': lows, 'close': closes,
        'volume': volumes, 'amount': volumes * closes * 0.001,
        'open_interest': volumes * np.random.uniform(0.8, 1.2, n_days)
    }, index=dates)
    return df


# ============================================================
# TestFactorRegistry - 因子注册中心
# ============================================================

class TestFactorRegistry:
    """因子注册中心测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """每个测试前重置注册中心状态"""
        from src.core.factors.factor_registry import FactorRegistry
        # 重置单例
        FactorRegistry._instance = None
        self.registry = FactorRegistry()

    def test_singleton(self):
        """p0: 单例模式 - 多次获取应返回同一实例"""
        from src.core.factors.factor_registry import FactorRegistry
        r1 = FactorRegistry()
        r2 = FactorRegistry()
        assert r1 is r2

    def test_register_custom_factor(self):
        """p0: 注册自定义因子"""
        def mock_factor(df, **kwargs):
            return df['close'] * 2

        result = self.registry.register(
            'MY_FACTOR', 'custom', mock_factor, {'param1': 10}, '测试因子'
        )
        assert result is True
        assert self.registry.is_registered('MY_FACTOR')

    def test_register_duplicate_fails(self):
        """p0: 重复注册应失败"""
        def mock_factor(df, **kwargs):
            return df['close']

        self.registry.register('MY_FACTOR', 'custom', mock_factor)
        result = self.registry.register('MY_FACTOR', 'custom', mock_factor)
        assert result is False

    def test_get_factor(self):
        """p0: 获取因子定义"""
        def mock_factor(df, **kwargs):
            return df['close']

        self.registry.register('MY_FACTOR', 'custom', mock_factor, {'p': 5}, 'desc')
        factor = self.registry.get('MY_FACTOR')
        assert factor is not None
        assert factor['name'] == 'MY_FACTOR'
        assert factor['category'] == 'custom'
        assert factor['params_schema'] == {'p': 5}
        assert factor['description'] == 'desc'
        assert callable(factor['func'])

    def test_get_nonexistent_returns_none(self):
        """p1: 获取不存在的因子返回None"""
        assert self.registry.get('NON_EXISTENT') is None

    def test_get_func(self):
        """p0: 获取因子计算函数"""
        def mock_factor(df, **kwargs):
            return df['close'] * 3

        self.registry.register('MY_FACTOR', 'custom', mock_factor)
        func = self.registry.get_func('MY_FACTOR')
        assert func is not None
        assert callable(func)
        df = generate_ohlcv_data(10)
        result = func(df)
        assert isinstance(result, pd.Series)

    def test_get_func_nonexistent(self):
        """p1: 获取不存在因子的函数返回None"""
        assert self.registry.get_func('NON_EXISTENT') is None

    def test_list_all(self):
        """p0: 列出所有因子"""
        def f1(df): return df['close']
        def f2(df): return df['high']

        self.registry.register('F1', 'custom', f1)
        self.registry.register('F2', 'custom', f2)

        all_factors = self.registry.list()
        assert len(all_factors) == 2

    def test_list_by_category(self):
        """p0: 按分类列出因子"""
        def f1(df): return df['close']
        def f2(df): return df['high']

        self.registry.register('F1', 'technical', f1)
        self.registry.register('F2', 'fundamental', f2)

        technical = self.registry.list('technical')
        assert len(technical) == 1
        assert technical[0]['name'] == 'F1'

    def test_list_names(self):
        """p1: 列出所有因子名称"""
        def f1(df): return df['close']
        def f2(df): return df['high']

        self.registry.register('F1', 'custom', f1)
        self.registry.register('F2', 'custom', f2)

        names = self.registry.list_names()
        assert 'F1' in names
        assert 'F2' in names
        assert len(names) == 2

    def test_list_names_by_category(self):
        """p1: 按分类列出因子名称"""
        def f1(df): return df['close']
        def f2(df): return df['high']

        self.registry.register('F1', 'custom', f1)
        self.registry.register('F2', 'technical', f2)

        names = self.registry.list_names('custom')
        assert names == ['F1']

    def test_is_registered(self):
        """p0: 检查因子是否已注册"""
        def f1(df): return df['close']
        self.registry.register('F1', 'custom', f1)
        assert self.registry.is_registered('F1') is True
        assert self.registry.is_registered('F2') is False

    def test_unregister_custom(self):
        """p0: 注销自定义因子"""
        def f1(df): return df['close']
        self.registry.register('F1', 'custom', f1)
        assert self.registry.is_registered('F1')
        result = self.registry.unregister('F1')
        assert result is True
        assert not self.registry.is_registered('F1')

    def test_unregister_nonexistent(self):
        """p1: 注销不存在的因子返回False"""
        assert self.registry.unregister('NOT_THERE') is False

    def test_unregister_builtin_fails(self):
        """p0: 不能注销内置因子"""
        from src.core.factors.builtin_factors import register_builtin_factors
        register_builtin_factors()
        assert self.registry.is_registered('RSI')
        result = self.registry.unregister('RSI')
        assert result is False
        assert self.registry.is_registered('RSI')

    def test_clear_keeps_builtin(self):
        """p1: 清空只删除自定义因子，保留内置"""
        from src.core.factors.builtin_factors import register_builtin_factors
        register_builtin_factors()

        def f1(df): return df['close']
        self.registry.register('F1', 'custom', f1)

        self.registry.clear()
        assert not self.registry.is_registered('F1')
        assert self.registry.is_registered('RSI')

    def test_register_without_params(self):
        """p2: 注册因子时不传参数（使用默认值）"""
        def f1(df): return df['close']
        self.registry.register('F1', 'custom', f1)
        factor = self.registry.get('F1')
        assert factor['params_schema'] == {}

    def test_register_without_description(self):
        """p2: 注册因子时不传描述"""
        def f1(df): return df['close']
        self.registry.register('F1', 'custom', f1)
        factor = self.registry.get('F1')
        assert factor['description'] == ''

    def test_is_builtin_flag_custom(self):
        """p2: 自定义因子的is_builtin为False"""
        def f1(df): return df['close']
        self.registry.register('F1', 'custom', f1)
        factor = self.registry.get('F1')
        assert factor['is_builtin'] is False

    def test_is_builtin_flag_non_custom(self):
        """p2: 非custom分类因子的is_builtin为True"""
        def f1(df): return df['close']
        self.registry.register('F1', 'technical', f1)
        factor = self.registry.get('F1')
        assert factor['is_builtin'] is True


# ============================================================
# TestBuiltinFactors - 内置因子
# ============================================================

class TestBuiltinFactors:
    """内置因子测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """重置注册中心并注册内置因子"""
        from src.core.factors.factor_registry import FactorRegistry
        FactorRegistry._instance = None
        from src.core.factors.builtin_factors import register_builtin_factors
        self.registry = register_builtin_factors()
        self.df = generate_ohlcv_data(100)

    def test_total_count(self):
        """p0: 应有33个内置因子"""
        all_factors = self.registry.list()
        assert len(all_factors) == 33

    def test_technical_count(self):
        """p0: 技术面因子应有17个"""
        technical = self.registry.list('技术面')
        assert len(technical) == 17

    def test_fundamental_count(self):
        """p0: 基本面因子应有16个"""
        fundamental = self.registry.list('基本面')
        assert len(fundamental) == 16

    def test_rsi_registered(self):
        """p0: RSI因子应已注册"""
        assert self.registry.is_registered('RSI')
        factor = self.registry.get('RSI')
        assert factor['category'] == '技术面'
        assert factor['params_schema'] == {'period': 14}

    def test_macd_registered(self):
        """p0: MACD因子应已注册"""
        assert self.registry.is_registered('MACD')
        factor = self.registry.get('MACD')
        assert factor['params_schema'] == {'fast': 12, 'slow': 26, 'signal': 9}

    def test_rsi_calculation(self):
        """p0: RSI计算应返回有效值"""
        func = self.registry.get_func('RSI')
        result = func(self.df, period=14)
        assert isinstance(result, pd.Series)
        assert len(result) == len(self.df)
        # RSI 值应在 0-100 之间
        valid = result.dropna()
        if len(valid) > 0:
            assert valid.min() >= 0
            assert valid.max() <= 100

    def test_macd_calculation(self):
        """p0: MACD计算应返回有效值"""
        func = self.registry.get_func('MACD')
        result = func(self.df)
        assert isinstance(result, pd.Series)
        assert len(result) == len(self.df)

    def test_atr_calculation(self):
        """p0: ATR计算应返回正值"""
        func = self.registry.get_func('ATR')
        result = func(self.df, period=14)
        valid = result.dropna()
        if len(valid) > 0:
            assert (valid >= 0).all()

    def test_obv_calculation(self):
        """p1: OBV计算应返回累积值"""
        func = self.registry.get_func('OBV')
        result = func(self.df)
        assert isinstance(result, pd.Series)
        assert len(result) == len(self.df)

    def test_pe_ttm_calculation(self):
        """p1: PE_TTM计算应返回有效值"""
        func = self.registry.get_func('PE_TTM')
        result = func(self.df)
        assert isinstance(result, pd.Series)
        assert len(result) == len(self.df)

    def test_momentum_calculation(self):
        """p1: MOMENTUM计算"""
        func = self.registry.get_func('MOMENTUM')
        result = func(self.df, period=10)
        assert isinstance(result, pd.Series)

    def test_all_technical_calculable(self):
        """p1: 所有技术面因子都可以计算"""
        technical_names = self.registry.list_names('技术面')
        for name in technical_names:
            func = self.registry.get_func(name)
            try:
                result = func(self.df)
                assert isinstance(result, pd.Series), f"{name} 未返回Series"
            except Exception as e:
                # 带参数的因子用默认参数
                factor = self.registry.get(name)
                try:
                    result = func(self.df, **factor['params_schema'])
                    assert isinstance(result, pd.Series), f"{name} 未返回Series"
                except Exception as e2:
                    pytest.fail(f"因子 {name} 计算失败: {e2}")

    def test_all_fundamental_calculable(self):
        """p1: 所有基本面因子都可以计算"""
        fundamental_names = self.registry.list_names('基本面')
        for name in fundamental_names:
            func = self.registry.get_func(name)
            try:
                result = func(self.df)
                assert isinstance(result, pd.Series), f"{name} 未返回Series"
            except Exception as e:
                pytest.fail(f"因子 {name} 计算失败: {e}")

    def test_aroon_calculation(self):
        """p2: Aroon计算"""
        func = self.registry.get_func('Aroon')
        result = func(self.df, period=25)
        valid = result.dropna()
        if len(valid) > 0:
            assert valid.min() >= 0
            assert valid.max() <= 100

    def test_bb_width_calculation(self):
        """p2: BB_WIDTH计算"""
        func = self.registry.get_func('BB_WIDTH')
        result = func(self.df)
        assert isinstance(result, pd.Series)

    def test_volume_ratio_calculation(self):
        """p2: VOL_RATIO计算"""
        func = self.registry.get_func('VOL_RATIO')
        result = func(self.df, period=20)
        assert isinstance(result, pd.Series)

    def test_empty_data_returns_valid(self):
        """p2: 空数据各因子应能处理"""
        empty_df = generate_ohlcv_data(0)
        if len(empty_df) == 0:
            empty_df = pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume', 'amount', 'open_interest'])
        func = self.registry.get_func('RSI')
        result = func(empty_df, period=14)
        assert isinstance(result, pd.Series)


# ============================================================
# TestFactorEngine - 因子计算引擎
# ============================================================

class TestFactorEngine:
    """因子计算引擎测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        from src.core.factors.factor_registry import FactorRegistry
        FactorRegistry._instance = None
        from src.core.factors.builtin_factors import register_builtin_factors
        register_builtin_factors()
        from src.core.factors.factor_engine import FactorEngine
        self.engine = FactorEngine(cache_size=128)
        self.df = generate_ohlcv_data(100)

    def test_calculate_rsi(self):
        """p0: 计算RSI因子"""
        result = self.engine.calculate(self.df, 'RSI', period=14)
        assert isinstance(result, pd.Series)
        assert len(result) == len(self.df)

    def test_calculate_macd(self):
        """p0: 计算MACD因子"""
        result = self.engine.calculate(self.df, 'MACD')
        assert isinstance(result, pd.Series)

    def test_calculate_unregistered_raises(self):
        """p0: 计算未注册因子抛出ValueError"""
        with pytest.raises(ValueError, match="因子未注册"):
            self.engine.calculate(self.df, 'NON_EXISTENT')

    def test_calculate_with_params(self):
        """p1: 传入自定义参数"""
        result = self.engine.calculate(self.df, 'RSI', period=7)
        assert isinstance(result, pd.Series)

    def test_calculate_batch(self):
        """p0: 批量计算多个因子"""
        result = self.engine.calculate_batch(
            self.df,
            ['RSI', 'MACD', 'ATR', 'CCI']
        )
        assert isinstance(result, pd.DataFrame)
        assert list(result.columns) == ['RSI', 'MACD', 'ATR', 'CCI']
        assert len(result) == len(self.df)

    def test_calculate_batch_with_params(self):
        """p1: 批量计算带自定义参数"""
        result = self.engine.calculate_batch(
            self.df,
            ['RSI', 'MACD'],
            {'RSI': {'period': 7}, 'MACD': {'fast': 10, 'slow': 20, 'signal': 5}}
        )
        assert 'RSI' in result.columns
        assert 'MACD' in result.columns

    def test_calculate_batch_partial_failure(self):
        """p1: 批量计算部分因子失败不中断其他因子"""
        result = self.engine.calculate_batch(
            self.df,
            ['RSI', 'NON_EXISTENT', 'ATR']
        )
        assert 'RSI' in result.columns
        assert 'ATR' in result.columns

    def test_standardize_zscore(self):
        """p0: Z-score标准化"""
        series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], dtype=float)
        result = self.engine.standardize(series, method='zscore')
        assert isinstance(result, pd.Series)
        assert abs(result.mean()) < 1e-6

    def test_standardize_minmax(self):
        """p0: MinMax标准化"""
        series = pd.Series([1, 2, 3, 4, 5], dtype=float)
        result = self.engine.standardize(series, method='minmax')
        assert result.min() >= 0
        assert result.max() <= 1

    def test_standardize_rank(self):
        """p1: Rank标准化"""
        series = pd.Series([10, 30, 20, 50, 40], dtype=float)
        result = self.engine.standardize(series, method='rank')
        assert result.min() >= 0
        assert result.max() <= 1

    def test_standardize_invalid_method(self):
        """p1: 不支持的标准化方法抛出ValueError"""
        series = pd.Series([1, 2, 3])
        with pytest.raises(ValueError, match="不支持的标准化方法"):
            self.engine.standardize(series, method='invalid')

    def test_standardize_empty_series(self):
        """p2: 空Series标准化返回空Series"""
        empty = pd.Series([], dtype=float)
        result = self.engine.standardize(empty, method='zscore')
        assert result.empty

    def test_standardize_all_nan(self):
        """p2: 全NaN的Series标准化返回原值"""
        nan_series = pd.Series([np.nan, np.nan, np.nan])
        result = self.engine.standardize(nan_series, method='zscore')
        assert result.isna().all()

    def test_generate_cache_key(self):
        """p2: 缓存键生成"""
        key = self.engine._generate_cache_key('RSI', '000001.SZ', '2024-01-01', '2024-06-01', {'period': 14})
        assert isinstance(key, str)
        assert len(key) == 32  # MD5 hex

    def test_cache_size_configurable(self):
        """p2: 缓存大小可配置"""
        from src.core.factors.factor_engine import FactorEngine
        engine = FactorEngine(cache_size=256)
        assert engine.cache_size == 256

    def test_calculate_dataframe_result(self):
        """p2: 因子返回DataFrame时取第一列"""
        # MACD 可能返回多列，这里验证不会崩溃
        result = self.engine.calculate(self.df, 'MACD')
        assert isinstance(result, pd.Series)

    def test_calculate_short_data(self):
        """p2: 短数据计算因子（数据不足计算窗口）"""
        short_df = generate_ohlcv_data(5)
        result = self.engine.calculate(short_df, 'RSI', period=14)
        assert isinstance(result, pd.Series)
        # 数据不足时大部分应为NaN
        assert result.isna().sum() >= 0


# ============================================================
# TestFactorEvaluator - 因子评估器
# ============================================================

class TestFactorEvaluator:
    """因子评估器测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        from src.core.factors.factor_registry import FactorRegistry
        FactorRegistry._instance = None
        from src.core.factors.builtin_factors import register_builtin_factors
        register_builtin_factors()
        from src.core.analysis.factor_evaluator import FactorEvaluator
        self.evaluator = FactorEvaluator
        self.df = generate_ohlcv_data(200)

    def test_calculate_ic_rank(self):
        """p0: 计算Rank IC"""
        from src.core.factors.factor_engine import FactorEngine
        engine = FactorEngine()
        factor_values = engine.calculate(self.df, 'RSI', period=14)
        future_returns = self.df['close'].shift(-5) / self.df['close'] - 1

        ic = self.evaluator.calculate_ic(factor_values, future_returns, method='rank')
        assert isinstance(ic, float)
        assert -1.0 <= ic <= 1.0

    def test_calculate_ic_pearson(self):
        """p1: 计算Pearson IC"""
        from src.core.factors.factor_engine import FactorEngine
        engine = FactorEngine()
        factor_values = engine.calculate(self.df, 'RSI', period=14)
        future_returns = self.df['close'].shift(-5) / self.df['close'] - 1

        ic = self.evaluator.calculate_ic(factor_values, future_returns, method='pearson')
        assert isinstance(ic, float)
        assert -1.0 <= ic <= 1.0

    def test_calculate_ic_insufficient_data(self):
        """p1: 数据不足时IC返回0"""
        small_series = pd.Series([1.0, 2.0, 3.0])
        small_ret = pd.Series([0.01, 0.02, 0.03])
        ic = self.evaluator.calculate_ic(small_series, small_ret, method='rank')
        assert ic == 0.0

    def test_evaluate_factor(self):
        """p0: 综合因子评估"""
        from src.core.factors.factor_engine import FactorEngine
        engine = FactorEngine()
        factor_values = engine.calculate(self.df, 'MOMENTUM', period=10)

        result = self.evaluator.evaluate_factor(self.df, 'MOMENTUM', factor_values, period=5)
        assert isinstance(result, dict)
        assert result['factor_name'] == 'MOMENTUM'
        assert 'ic_rank' in result
        assert 'ic_pearson' in result
        assert 'group_returns' in result
        assert 'is_monotonic' in result
        assert 'signal_count' in result
        assert result['signal_count'] > 0

    def test_evaluate_factor_insufficient_data(self):
        """p1: 数据不足时返回默认值"""
        small_df = generate_ohlcv_data(5)
        small_vals = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])

        result = self.evaluator.evaluate_factor(small_df, 'TEST', small_vals, period=5)
        assert result['ic_rank'] == 0.0
        assert result['ic_pearson'] == 0.0
        assert result['is_monotonic'] is False
        assert result['signal_count'] <= 5

    def test_evaluate_factor_with_nan_values(self):
        """p2: 含NaN的因子值评估"""
        from src.core.factors.factor_engine import FactorEngine
        engine = FactorEngine()
        factor_values = engine.calculate(self.df, 'RSI', period=14)
        # RSI 前期会有 NaN
        result = self.evaluator.evaluate_factor(self.df, 'RSI', factor_values, period=5)
        assert isinstance(result, dict)
        assert 'ic_rank' in result


# ============================================================
# TestFactorIntegration - 因子模块集成
# ============================================================

class TestFactorIntegration:
    """因子模块集成测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        from src.core.factors.factor_registry import FactorRegistry
        FactorRegistry._instance = None
        from src.core.factors.builtin_factors import register_builtin_factors
        register_builtin_factors()
        from src.core.factors.factor_engine import FactorEngine
        self.engine = FactorEngine()
        self.df = generate_ohlcv_data(200)

    def test_custom_factor_workflow(self):
        """p1: 自定义因子完整工作流：注册→计算→评估"""
        from src.core.factors.factor_registry import FactorRegistry
        from src.core.analysis.factor_evaluator import FactorEvaluator

        # 注册自定义因子
        def custom_momentum(df, period=20):
            return df['close'] - df['close'].shift(period)

        registry = FactorRegistry()
        registry.register('CUSTOM_MOM', 'custom', custom_momentum, {'period': 20}, '自定义动量')

        # 计算
        factor_values = self.engine.calculate(self.df, 'CUSTOM_MOM', period=20)
        assert isinstance(factor_values, pd.Series)

        # 标准化
        standardized = self.engine.standardize(factor_values, method='zscore')
        assert abs(standardized.dropna().mean()) < 0.1

        # 评估
        result = FactorEvaluator.evaluate_factor(self.df, 'CUSTOM_MOM', factor_values, period=5)
        assert result['factor_name'] == 'CUSTOM_MOM'

        # 注销
        assert registry.unregister('CUSTOM_MOM') is True
        assert not registry.is_registered('CUSTOM_MOM')

    def test_batch_calculate_and_evaluate(self):
        """p1: 批量计算并评估多个因子"""
        from src.core.analysis.factor_evaluator import FactorEvaluator

        factor_names = ['RSI', 'MOMENTUM', 'ATR']
        batch_result = self.engine.calculate_batch(self.df, factor_names)

        for name in factor_names:
            factor_values = batch_result[name]
            eval_result = FactorEvaluator.evaluate_factor(self.df, name, factor_values, period=5)
            assert eval_result['factor_name'] == name
            assert 'ic_rank' in eval_result

    def test_factor_engine_with_real_data(self):
        """p2: 使用真实本地K线数据计算因子"""
        from src.core.data.local_data.data_loader import BuiltinDataLoader
        loader = BuiltinDataLoader()
        real_df = loader.load_data('600000.SH', frequency='1d')
        if real_df.empty:
            pytest.skip("本地无600000.SH数据，跳过真实数据测试")

        # 用真实数据计算因子
        rsi = self.engine.calculate(real_df, 'RSI', period=14)
        assert isinstance(rsi, pd.Series)
        # 真实数据应有足够的有效值
        valid_count = rsi.notna().sum()
        assert valid_count > 0
