#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_tqsdk_executor.py

#!/usr/bin/env python3
"""
TqSdk 交易执行器测试

覆盖功能：
1. 懒加载初始化
2. 认证（username+password）
3. 模拟/实盘模式
4. 下单（限价/市价）
5. 撤单
6. 持仓查询
7. 健康检查
8. 重连
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.tqsdk_executor import TqSdkExecutor
from test.fixtures.test_data import TEST_ORDER


class TestTqSdkExecutor:
    """TqSdk交易执行器测试"""

    def test_init_without_credentials(self):
        """测试: 无凭证初始化"""
        with patch('src.core.execution.tqsdk_executor._TQSDK_AVAILABLE', True):
            executor = TqSdkExecutor(username=None, password=None)
            assert executor._connected is False, "应未连接"
            print("✅ 无凭证初始化成功")

    def test_init_with_credentials(self):
        """测试: 带凭证初始化"""
        executor = TqSdkExecutor(username='test', password='test')
        assert executor.username == 'test', "用户名应匹配"
        print("✅ 带凭证初始化成功")

    def test_order_stock_limit(self):
        """测试: 限价单"""
        with patch('src.core.execution.tqsdk_executor._TQSDK_AVAILABLE', True), \
             patch('src.core.execution.tqsdk_executor.TqApi') as MockTqApi:

            mock_api = MagicMock()
            mock_order = MagicMock()
            mock_order.order_id = 'TQ_ORDER_001'
            mock_api.insert_order.return_value = mock_order
            MockTqApi.return_value = mock_api

            executor = TqSdkExecutor(username='test', password='test')
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            assert result['order_id'] == 'TQ_ORDER_001', "订单ID应匹配"
            assert result['symbol'] == TEST_ORDER['symbol'], "品种应匹配"
            print("✅ 限价单成功")

    def test_order_stock_market(self):
        """测试: 市价单"""
        with patch('src.core.execution.tqsdk_executor._TQSDK_AVAILABLE', True), \
             patch('src.core.execution.tqsdk_executor.TqApi') as MockTqApi:

            mock_api = MagicMock()
            mock_order = MagicMock()
            mock_order.order_id = 'TQ_ORDER_002'
            mock_api.insert_order.return_value = mock_order
            MockTqApi.return_value = mock_api

            executor = TqSdkExecutor(username='test', password='test')
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='market',
                order_volume=10
            )

            assert result['status'] == 'submitted', "订单应提交"
            # 市价单价格应为0
            assert result['price'] == 0, "市价单价格应为0"
            print("✅ 市价单成功")

    def test_cancel_order(self):
        """测试: 撤单"""
        with patch('src.core.execution.tqsdk_executor._TQSDK_AVAILABLE', True), \
             patch('src.core.execution.tqsdk_executor.TqApi') as MockTqApi:

            mock_api = MagicMock()
            MockTqApi.return_value = mock_api

            executor = TqSdkExecutor(username='test', password='test')
            result = executor.cancel_order('TQ_ORDER_001')

            assert result is True, "撤单应成功"
            mock_api.cancel_order.assert_called_with('TQ_ORDER_001')
            print("✅ 撤单成功")

    def test_get_positions(self):
        """测试: 获取持仓"""
        with patch('src.core.execution.tqsdk_executor._TQSDK_AVAILABLE', True), \
             patch('src.core.execution.tqsdk_executor.TqApi') as MockTqApi:

            import pandas as pd
            mock_api = MagicMock()
            mock_positions = MagicMock()
            mock_positions.to_df.return_value = pd.DataFrame({
                'symbol': ['rb2501.SHFE'],
                'volume': [10],
                'avg_price': [3850.0]
            })
            mock_api.get_position.return_value = mock_positions
            MockTqApi.return_value = mock_api

            executor = TqSdkExecutor(username='test', password='test')
            df = executor.get_positions()

            assert not df.empty, "持仓数据不应为空"
            print("✅ 获取持仓成功")