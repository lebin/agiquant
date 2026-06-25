#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_tiger_executor.py

"""
老虎证券交易执行器测试

覆盖功能：
1. 无凭证初始化
2. tiger_id + private_key认证
3. 下单
4. 撤单
5. 持仓查询
6. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.tiger_executor import TigerExecutor
from test.fixtures.test_data import TEST_ORDER


class TestTigerExecutor:
    """老虎证券交易执行器测试"""

    def test_init_without_credentials(self):
        """测试: 无凭证初始化"""
        with patch('src.core.execution.tiger_executor._TIGER_AVAILABLE', True):
            executor = TigerExecutor(tiger_id=None, private_key=None)
            assert executor.tiger_id == '', "tiger_id应为空"
            assert executor._connected is False, "应未连接"
            print("✅ 无凭证初始化成功")

    def test_init_with_credentials(self):
        """测试: 带凭证初始化"""
        executor = TigerExecutor(tiger_id='test_id', private_key='test_key')
        assert executor.tiger_id == 'test_id', "tiger_id应匹配"
        print("✅ 带凭证初始化成功")

    def test_tiger_not_available(self):
        """测试: tigeropen不可用"""
        with patch('src.core.execution.tiger_executor._TIGER_AVAILABLE', False):
            executor = TigerExecutor()
            with pytest.raises(RuntimeError) as exc:
                executor._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ tigeropen不可用处理正确")

    def test_order_stock(self):
        """测试: 下单"""
        with patch('src.core.execution.tiger_executor._TIGER_AVAILABLE', True), \
             patch('src.core.execution.tiger_executor.OrderSide') as MockOrderSide, \
             patch('src.core.execution.tiger_executor.TigerOrderType') as MockOrderType, \
             patch('src.core.execution.tiger_executor.TimeInForce') as MockTimeInForce, \
             patch('src.core.execution.tiger_executor.TradeClient') as MockClient:

            MockOrderSide.BUY = 'BUY'
            MockOrderType.LMT = 'LMT'
            MockOrderType.MKT = 'MKT'
            MockTimeInForce.DAY = 'DAY'
            mock_client = MagicMock()
            mock_order = MagicMock()
            mock_order.order_id = 'TIGER_ORDER_001'
            mock_client.place_order.return_value = mock_order
            MockClient.return_value = mock_client

            executor = TigerExecutor(tiger_id='test_id', private_key='test_key')
            executor._client = mock_client
            executor._connected = True
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            assert result['order_id'] == 'TIGER_ORDER_001', "订单ID应匹配"
            print("✅ 下单成功")

    def test_cancel_order(self):
        """测试: 撤单"""
        with patch('src.core.execution.tiger_executor._TIGER_AVAILABLE', True), \
             patch('src.core.execution.tiger_executor.TradeClient') as MockClient:

            mock_client = MagicMock()
            mock_client.cancel_order.return_value = True
            MockClient.return_value = mock_client

            executor = TigerExecutor(tiger_id='test_id', private_key='test_key')
            executor._client = mock_client
            executor._connected = True
            result = executor.cancel_order('TIGER_ORDER_001')

            assert result is True, "撤单应成功"
            print("✅ 撤单成功")

    def test_get_positions(self):
        """测试: 获取持仓"""
        with patch('src.core.execution.tiger_executor._TIGER_AVAILABLE', True), \
             patch('src.core.execution.tiger_executor.TradeClient') as MockClient:

            mock_client = MagicMock()
            mock_pos = MagicMock()
            mock_pos.symbol = 'AAPL'
            mock_pos.quantity = 100
            mock_pos.avg_price = 150.0
            mock_pos.market_price = 155.0
            mock_pos.unrealized_pnl = 500.0
            mock_client.get_positions.return_value = [mock_pos]
            MockClient.return_value = mock_client

            executor = TigerExecutor(tiger_id='test_id', private_key='test_key')
            executor._client = mock_client
            executor._connected = True
            df = executor.get_positions()

            assert not df.empty, "持仓数据不应为空"
            print("✅ 获取持仓成功")