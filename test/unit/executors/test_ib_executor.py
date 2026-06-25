#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_ib_executor.py

"""
盈透证券交易执行器测试

覆盖功能：
1. 无配置初始化
2. host + port + client_id认证
3. 下单
4. 撤单
5. 持仓查询
6. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.ib_executor import IBExecutor
from test.fixtures.test_data import TEST_ORDER


class TestIBExecutor:
    """盈透证券交易执行器测试"""

    def test_init_without_config(self):
        """测试: 无配置初始化"""
        with patch('src.core.execution.ib_executor._IB_AVAILABLE', True):
            executor = IBExecutor()
            assert executor.host == '127.0.0.1', "host应为默认值"
            assert executor.port == 7497, "port应为默认值"
            assert executor.client_id == 1, "client_id应为默认值"
            assert executor._connected is False, "应未连接"
            print("✅ 无配置初始化成功")

    def test_init_with_config(self):
        """测试: 带配置初始化"""
        executor = IBExecutor(host='192.168.1.100', port=4001, client_id=5)
        assert executor.host == '192.168.1.100', "host应匹配"
        assert executor.port == 4001, "port应匹配"
        assert executor.client_id == 5, "client_id应匹配"
        print("✅ 带配置初始化成功")

    def test_ib_not_available(self):
        """测试: ib_insync不可用"""
        with patch('src.core.execution.ib_executor._IB_AVAILABLE', False):
            executor = IBExecutor()
            with pytest.raises(RuntimeError) as exc:
                executor._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ ib_insync不可用处理正确")

    def test_order_stock(self):
        """测试: 下单"""
        with patch('src.core.execution.ib_executor._IB_AVAILABLE', True), \
             patch('src.core.execution.ib_executor.ib') as mock_ib:

            mock_ib_inst = MagicMock()
            mock_trade = MagicMock()
            mock_trade.order.orderId = 'IB_ORDER_001'
            mock_ib_inst.placeOrder.return_value = mock_trade
            mock_ib.IB.return_value = mock_ib_inst

            executor = IBExecutor()
            executor._ib = mock_ib_inst
            executor._connected = True
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            assert result['order_id'] == 'IB_ORDER_001', "订单ID应匹配"
            print("✅ 下单成功")

    def test_cancel_order(self):
        """测试: 撤单"""
        with patch('src.core.execution.ib_executor._IB_AVAILABLE', True), \
             patch('src.core.execution.ib_executor.ib') as mock_ib:

            mock_ib_inst = MagicMock()
            mock_ib.IB.return_value = mock_ib_inst

            executor = IBExecutor()
            executor._ib = mock_ib_inst
            executor._connected = True
            result = executor.cancel_order(12345)  # IB 使用整数订单ID

            assert result is True, "撤单应成功"
            print("✅ 撤单成功")

    def test_get_positions(self):
        """测试: 获取持仓"""
        with patch('src.core.execution.ib_executor._IB_AVAILABLE', True), \
             patch('src.core.execution.ib_executor.ib') as mock_ib:

            mock_ib_inst = MagicMock()
            mock_pos = MagicMock()
            mock_pos.contract.symbol = 'AAPL'
            mock_pos.position = 100
            mock_pos.avgCost = 150.0
            mock_pos.marketPrice = 155.0
            mock_pos.unrealizedPNL = 500.0
            mock_ib_inst.positions.return_value = [mock_pos]
            mock_ib.IB.return_value = mock_ib_inst

            executor = IBExecutor()
            executor._ib = mock_ib_inst
            executor._connected = True
            df = executor.get_positions()

            assert not df.empty, "持仓数据不应为空"
            print("✅ 获取持仓成功")