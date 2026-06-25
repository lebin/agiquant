#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_futu_executor.py

"""
富途证券交易执行器测试

覆盖功能：
1. 无配置初始化
2. host + port认证
3. 下单
4. 撤单
5. 持仓查询
6. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.futu_executor import FutuExecutor
from test.fixtures.test_data import TEST_ORDER


class TestFutuExecutor:
    """富途证券交易执行器测试"""

    def test_init_without_config(self):
        """测试: 无配置初始化（使用默认参数）"""
        with patch('src.core.execution.futu_executor._FUTU_AVAILABLE', True), \
             patch('src.core.execution.futu_executor.TrdMarket') as MockTrdMarket:
            MockTrdMarket.return_value = 'HK'
            executor = FutuExecutor()
            assert executor.host == '127.0.0.1', "host应为默认值"
            assert executor.port == 11111, "port应为默认值"
            assert executor._connected is False, "应未连接"
            print("✅ 无配置初始化成功")

    def test_init_with_config(self):
        """测试: 带配置初始化"""
        executor = FutuExecutor(host='192.168.1.100', port=22222)
        assert executor.host == '192.168.1.100', "host应匹配"
        assert executor.port == 22222, "port应匹配"
        print("✅ 带配置初始化成功")

    def test_futu_not_available(self):
        """测试: futu-api不可用"""
        with patch('src.core.execution.futu_executor._FUTU_AVAILABLE', False):
            executor = FutuExecutor()
            with pytest.raises(RuntimeError) as exc:
                executor._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ futu-api不可用处理正确")

    def test_order_stock(self):
        """测试: 下单"""
        with patch('src.core.execution.futu_executor._FUTU_AVAILABLE', True), \
             patch('src.core.execution.futu_executor.TrdMarket') as MockTrdMarket, \
             patch('src.core.execution.futu_executor.OrderSide') as MockOrderSide, \
             patch('src.core.execution.futu_executor.OrderType') as MockOrderType, \
             patch('src.core.execution.futu_executor.TimeInForce') as MockTimeInForce, \
             patch('src.core.execution.futu_executor.OpenSecTradeContext') as MockContext:

            MockTrdMarket.return_value = 'HK'
            MockOrderSide.BUY = 'BUY'
            MockOrderType.NORMAL = 'NORMAL'
            MockTimeInForce.DAY = 'DAY'
            mock_ctx = MagicMock()
            mock_data = MagicMock()
            mock_data.order_id = 'FUTU_ORDER_001'
            mock_ctx.place_order.return_value = (0, mock_data)
            MockContext.return_value = mock_ctx

            executor = FutuExecutor()
            executor._trade_ctx = mock_ctx
            executor._connected = True
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            assert result['order_id'] == 'FUTU_ORDER_001', "订单ID应匹配"
            print("✅ 下单成功")

    def test_cancel_order(self):
        """测试: 撤单"""
        with patch('src.core.execution.futu_executor._FUTU_AVAILABLE', True), \
             patch('src.core.execution.futu_executor.TrdMarket') as MockTrdMarket, \
             patch('src.core.execution.futu_executor.OpenSecTradeContext') as MockContext:

            MockTrdMarket.return_value = 'HK'
            mock_ctx = MagicMock()
            mock_ctx.modify_order.return_value = (0, None)
            MockContext.return_value = mock_ctx

            executor = FutuExecutor()
            executor._trade_ctx = mock_ctx
            executor._connected = True
            result = executor.cancel_order('FUTU_ORDER_001')

            assert result is True, "撤单应成功"
            print("✅ 撤单成功")

    def test_get_positions(self):
        """测试: 获取持仓"""
        with patch('src.core.execution.futu_executor._FUTU_AVAILABLE', True), \
             patch('src.core.execution.futu_executor.TrdMarket') as MockTrdMarket, \
             patch('src.core.execution.futu_executor.OpenSecTradeContext') as MockContext:

            MockTrdMarket.return_value = 'HK'
            import pandas as pd
            mock_ctx = MagicMock()
            mock_df = pd.DataFrame({'symbol': ['AAPL'], 'qty': [100], 'price': [150.0]})
            mock_data = MagicMock()
            mock_data.to_pd.return_value = mock_df
            mock_ctx.position_list_query.return_value = (0, mock_data)
            MockContext.return_value = mock_ctx

            executor = FutuExecutor()
            executor._trade_ctx = mock_ctx
            executor._connected = True
            df = executor.get_positions()

            assert not df.empty, "持仓数据不应为空"
            print("✅ 获取持仓成功")

    def test_to_futu_code(self):
        """测试: 代码格式转换"""
        executor = FutuExecutor()
        assert executor._to_futu_code('AAPL.US') == 'US.AAPL', "美股格式应正确"
        assert executor._to_futu_code('0700.HK') == 'HK.0700', "港股格式应正确"
        assert executor._to_futu_code('000001.SZ') == 'SZ.000001', "深股格式应正确"
        print("✅ 代码格式转换成功")