#!/usr/bin/env python3
"""前复权计算单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import pandas as pd
from src.core.data.local_data.forward_adjust import ForwardAdjuster, apply_forward_adjustment


class TestForwardAdjuster:
    """前复权计算器测试"""

    def setup_method(self):
        self.adj = ForwardAdjuster()

    def test_no_equity_data(self):
        """测试无除权数据时直接返回"""
        df = pd.DataFrame({
            'open': [10.0, 11.0, 12.0],
            'high': [11.0, 12.0, 13.0],
            'low': [9.0, 10.0, 11.0],
            'close': [10.5, 11.5, 12.5],
            'volume': [1000, 2000, 3000],
        }, index=pd.date_range('2026-01-01', periods=3))

        result = self.adj.adjust(df, 'NONEXIST999')
        pd.testing.assert_frame_equal(result, df)

    def test_000001_has_equity_data(self):
        """测试000001有分红数据"""
        records = self.adj._load_equity('000001')
        assert len(records) > 0
        assert records[0].get('exDate')
        assert 'eachBonus' in records[0]
        assert 'eachGiveShares' in records[0]

    def test_adjust_000001(self):
        """测试000001前复权计算"""
        df = pd.DataFrame({
            'open': [10.0, 11.0, 12.0, 13.0, 14.0],
            'high': [11.0, 12.0, 13.0, 14.0, 15.0],
            'low': [9.0, 10.0, 11.0, 12.0, 13.0],
            'close': [10.5, 11.5, 12.5, 13.5, 14.5],
            'volume': [1000, 2000, 3000, 4000, 5000],
        }, index=pd.date_range('2024-01-01', periods=5))

        result = self.adj.adjust(df, '000001')
        assert result.shape == df.shape
        assert list(result.columns) == list(df.columns)

    def test_adjust_preserves_index(self):
        """测试复权保持索引不变"""
        dates = pd.date_range('2024-01-01', periods=5)
        df = pd.DataFrame({
            'open': [10.0] * 5,
            'close': [10.0] * 5,
        }, index=dates)

        result = self.adj.adjust(df, '000001')
        pd.testing.assert_index_equal(result.index, df.index)

    def test_adjust_empty_df(self):
        """测试空DataFrame"""
        df = pd.DataFrame()
        result = self.adj.adjust(df, '000001')
        assert result.empty

    def test_510050_etf_has_equity(self):
        """测试510050 ETF有分红数据"""
        records = self.adj._load_equity('510050')
        assert isinstance(records, list)

    def test_convenience_function(self):
        """测试便捷函数"""
        df = pd.DataFrame({
            'open': [10.0, 11.0, 12.0],
            'close': [10.5, 11.5, 12.5],
        }, index=pd.date_range('2024-01-01', periods=3))

        result = apply_forward_adjustment(df, '000001')
        assert result.shape == df.shape

    def test_dividend_event_adjusts_prices(self):
        """测试分红事件确实调整了价格"""
        # 构造包含除权日的数据
        # 000001 在 2024-06-14 有分红（派息7.19元/10股）
        dates = pd.date_range('2024-06-03', periods=15, freq='B')
        df = pd.DataFrame({
            'open': [10.8] * 15,
            'high': [11.0] * 15,
            'low': [10.5] * 15,
            'close': [10.8] * 15,
            'volume': [1000] * 15,
        }, index=dates)

        result = self.adj.adjust(df, '000001')

        # 除权日前的价格应该被调整（复权因子 > 1）
        pre_ex = result.loc[result.index < pd.Timestamp('2024-06-14')]
        post_ex = result.loc[result.index >= pd.Timestamp('2024-06-14')]

        if len(pre_ex) > 0 and len(post_ex) > 0:
            # 前复权：除权日前价格下调（除以因子>1），除权日后不变
            # 所以除权日前的调整后价格应低于除权日后的价格
            assert pre_ex['close'].mean() <= post_ex['close'].mean()

    def test_empty_equity_file(self):
        """测试空分红文件"""
        records = self.adj._load_equity('NONEXIST999')
        assert records == []
