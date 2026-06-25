#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/fixtures/mock_factories.py

#!/usr/bin/env python3
"""
Mock工厂 - 用于模拟第三方依赖
"""

import pytest
from unittest.mock import MagicMock, patch
from typing import Dict, Any


class MockDataSourceFactory:
    """Mock数据源工厂"""

    @staticmethod
    def create_mock_data_source(name: str, **kwargs):
        """创建Mock数据源"""
        mock = MagicMock()
        mock.get_history.return_value = _create_mock_kline_data()
        mock.get_full_tick.return_value = _create_mock_tick_data()
        mock.check_health.return_value = True
        mock.reconnect.return_value = None
        return mock

    @staticmethod
    def create_failing_data_source(name: str):
        """创建会失败的数据源"""
        mock = MagicMock()
        mock.get_history.side_effect = Exception("模拟数据源错误")
        mock.get_full_tick.side_effect = Exception("模拟数据源错误")
        mock.check_health.return_value = False
        return mock


def _create_mock_kline_data():
    """创建Mock K线数据"""
    import pandas as pd
    import numpy as np
    dates = pd.date_range('2025-01-01', periods=50, freq='D')
    return pd.DataFrame({
        'open': np.random.randn(50) * 10 + 100,
        'high': np.random.randn(50) * 10 + 105,
        'low': np.random.randn(50) * 10 + 95,
        'close': np.random.randn(50) * 10 + 100,
        'volume': np.random.randint(1000, 10000, 50)
    }, index=dates)


def _create_mock_tick_data():
    """创建Mock Tick数据"""
    return {
        'rb2501.SHFE': {
            'symbol': 'rb2501.SHFE',
            'last_price': 3850.0,
            'bid_price': 3849.0,
            'ask_price': 3851.0,
            'volume': 125000,
            'high': 3860.0,
            'low': 3840.0,
            'open': 3850.0,
            'close': 3850.0,
            'timestamp': '2025-01-01T10:30:00'
        }
    }