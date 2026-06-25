#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/fixtures/mock_executors.py

#!/usr/bin/env python3
"""
Mock执行器 - 用于模拟交易接口
"""

from unittest.mock import MagicMock
import pandas as pd


class MockExecutorFactory:
    """Mock执行器工厂"""

    @staticmethod
    def create_mock_executor(name: str):
        """创建Mock执行器"""
        mock = MagicMock()
        mock.order_stock.return_value = {
            'order_id': 'MOCK_ORDER_001',
            'status': 'submitted',
            'symbol': 'rb2501.SHFE',
            'order_volume': 10,
            'price': 3850.0
        }
        mock.cancel_order.return_value = True
        mock.get_positions.return_value = pd.DataFrame({
            'symbol': ['rb2501.SHFE'],
            'quantity': [10],
            'avg_price': [3850.0],
            'market_price': [3860.0],
            'unrealized_pnl': [100.0]
        })
        mock.get_account_info.return_value = {
            'balance': 100000.0,
            'available': 95000.0,
            'margin': 5000.0
        }
        return mock