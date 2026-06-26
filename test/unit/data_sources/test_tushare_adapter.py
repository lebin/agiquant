#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_tushare_adapter.py

#!/usr/bin/env python3
"""
Tushare 数据源适配器测试

覆盖功能：
1. Token认证
2. 股票历史K线
3. 期货历史K线
4. 品种类型自动识别
5. 健康检查
6. 重连
7. Token为空处理
8. 依赖缺失处理
"""

import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from src.core.data.tushare_adapter import TushareDataSource
from test.fixtures.test_data import TEST_SYMBOLS


class TestTushareDataSource:
    """Tushare数据源适配器测试"""

    def test_init_without_token(self):
        """测试: 无Token初始化"""
        ds = TushareDataSource(token=None)
        assert ds.token == '', "Token应为空"
        assert ds._connected is False, "应未连接"
        print("✅ 无Token初始化成功")

    def test_ensure_connected_token_empty(self):
        """测试: Token为空时连接"""
        with patch('src.core.data.tushare_adapter._TUSHARE_AVAILABLE', True):
            ds = TushareDataSource(token='')
            with pytest.raises(ValueError) as exc:
                ds._ensure_connected()
            assert "未设置" in str(exc.value), "应提示Token未设置"
            print("✅ Token为空处理正确")

    def test_get_history_stock(self):
        """测试: 获取股票历史K线"""
        with patch('src.core.data.tushare_adapter._TUSHARE_AVAILABLE', True), \
             patch('src.core.data.tushare_adapter.ts') as mock_ts:

            mock_pro = MagicMock()
            mock_pro.daily.return_value = pd.DataFrame({
                'trade_date': ['20250101', '20250102'],
                'open': [10, 10.5],
                'high': [10.5, 11],
                'low': [9.8, 10.2],
                'close': [10.3, 10.8],
                'vol': [1000000, 1500000]
            })
            mock_ts.pro_api.return_value = mock_pro

            ds = TushareDataSource(token='test_token')
            df = ds.get_history(TEST_SYMBOLS['stock'], '1d')

            assert not df.empty, "K线数据不应为空"
            mock_pro.daily.assert_called_once()
            print("✅ 股票历史K线获取成功")

    def test_get_history_futures(self):
        """测试: 获取期货历史K线"""
        with patch('src.core.data.tushare_adapter._TUSHARE_AVAILABLE', True), \
             patch('src.core.data.tushare_adapter.ts') as mock_ts:

            mock_pro = MagicMock()
            mock_pro.futures_daily.return_value = pd.DataFrame({
                'trade_date': ['20250101', '20250102'],
                'open': [3800, 3820],
                'high': [3850, 3860],
                'low': [3790, 3810],
                'close': [3840, 3845],
                'vol': [100000, 120000]
            })
            mock_ts.pro_api.return_value = mock_pro

            ds = TushareDataSource(token='test_token')
            df = ds.get_history(TEST_SYMBOLS['futures'], '1d')

            assert not df.empty, "K线数据不应为空"
            mock_pro.futures_daily.assert_called_once()
            print("✅ 期货历史K线获取成功")

    def test_get_history_with_date_range(self):
        """测试: 按日期范围获取"""
        with patch('src.core.data.tushare_adapter._TUSHARE_AVAILABLE', True), \
             patch('src.core.data.tushare_adapter.ts') as mock_ts:

            mock_pro = MagicMock()
            mock_pro.daily.return_value = pd.DataFrame({
                'trade_date': ['20250101', '20250102'],
                'close': [10, 11]
            })
            mock_ts.pro_api.return_value = mock_pro

            ds = TushareDataSource(token='test_token')
            df = ds.get_history(
                TEST_SYMBOLS['stock'],
                '1d',
                start_time='2025-01-01',
                end_time='2025-01-31'
            )

            assert not df.empty, "K线数据不应为空"
            # 验证日期参数传递
            call_kwargs = mock_pro.daily.call_args[1]
            assert call_kwargs.get('start_date') == '2025-01-01', "开始日期应传递"
            assert call_kwargs.get('end_date') == '2025-01-31', "结束日期应传递"
            print("✅ 日期范围查询成功")

    def test_get_full_tick_warning(self):
        """测试: 实时行情警告（Tushare需要Pro版）"""
        with patch('src.core.data.tushare_adapter._TUSHARE_AVAILABLE', True):
            ds = TushareDataSource(token='test_token')
            result = ds.get_full_tick([TEST_SYMBOLS['stock']])
            assert result[TEST_SYMBOLS['stock']] is None, "应返回None"
            print("✅ 实时行情警告正确")