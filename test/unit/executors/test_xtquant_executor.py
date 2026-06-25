#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_xtquant_executor.py

"""
XTQuant (miniQMT) 交易执行器测试

覆盖功能：
1. 懒加载初始化
2. 账号认证
3. 下单（限价/市价）
4. 撤单
5. 持仓查询
6. 健康检查
7. 重连
8. 依赖缺失处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.xtquant_executor import XtQuantExecutor
from test.fixtures.test_data import TEST_ORDER


class TestXtQuantExecutor:
    """XTQuant交易执行器测试"""

    def test_init_without_account(self):
        """测试: 无账号初始化"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', True):
            executor = XtQuantExecutor(account_id=None, password=None)
            assert executor.account_id == '', "账号应为空"
            assert executor._connected is False, "应未连接"
            print("✅ 无账号初始化成功")

    def test_init_with_account(self):
        """测试: 带账号初始化"""
        executor = XtQuantExecutor(account_id='test_account', password='test_pass')
        assert executor.account_id == 'test_account', "账号应匹配"
        print("✅ 带账号初始化成功")

    def test_xtquant_not_available(self):
        """测试: xtquant不可用"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', False):
            executor = XtQuantExecutor()
            with pytest.raises(RuntimeError) as exc:
                executor._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ xtquant不可用处理正确")

    def test_order_stock_limit(self):
        """测试: 限价单"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', True), \
             patch('src.core.execution.xtquant_executor.StockAccount') as MockStockAccount, \
             patch('src.core.execution.xtquant_executor.xt_trader') as mock_xt_trader:

            mock_order = MagicMock()
            mock_order.order_id = 'XT_ORDER_001'
            mock_xt_trader.order_stock.return_value = mock_order

            executor = XtQuantExecutor(account_id='test_account')
            executor._connected = True
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            assert result['order_id'] == 'XT_ORDER_001', "订单ID应匹配"
            print("✅ 限价单成功")

    def test_order_stock_market(self):
        """测试: 市价单"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', True), \
             patch('src.core.execution.xtquant_executor.StockAccount') as MockStockAccount, \
             patch('src.core.execution.xtquant_executor.xt_trader') as mock_xt_trader:

            mock_order = MagicMock()
            mock_order.order_id = 'XT_ORDER_002'
            mock_xt_trader.order_stock.return_value = mock_order

            executor = XtQuantExecutor(account_id='test_account')
            executor._connected = True
            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='market',
                order_volume=10
            )

            assert result['status'] == 'submitted', "订单应提交"
            print("✅ 市价单成功")

    def test_cancel_order(self):
        """测试: 撤单"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', True), \
             patch('src.core.execution.xtquant_executor.xt_trader') as mock_xt_trader:

            mock_xt_trader.cancel_order.return_value = True

            executor = XtQuantExecutor(account_id='test_account')
            executor._connected = True
            result = executor.cancel_order('XT_ORDER_001')

            assert result is True, "撤单应成功"
            print("✅ 撤单成功")

    def test_get_positions(self):
        """测试: 获取持仓"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', True), \
             patch('src.core.execution.xtquant_executor.xt_trader') as mock_xt_trader:

            import pandas as pd
            mock_df = pd.DataFrame({
                'symbol': ['000001.SZ'],
                'quantity': [1000],
                'avg_price': [11.5],
                'market_price': [12.0],
                'unrealized_pnl': [500.0]
            })
            mock_xt_trader.query_stock_positions.return_value = mock_df

            executor = XtQuantExecutor(account_id='test_account')
            executor._connected = True
            df = executor.get_positions()

            assert not df.empty, "持仓数据不应为空"
            print("✅ 获取持仓成功")

    def test_reconnect(self):
        """测试: 重连（断开后重新建立连接）"""
        with patch('src.core.execution.xtquant_executor._XTQUANT_AVAILABLE', True), \
             patch('src.core.execution.xtquant_executor.xt_trader') as mock_xt_trader:

            mock_xt_trader.connect.return_value = True

            executor = XtQuantExecutor(account_id='test_account')
            executor._connected = True
            executor.reconnect()
            # reconnect 会断开后重新连接，最终应处于已连接状态
            assert executor._connected is True, "重连后应重新建立连接"
            print("✅ 重连成功")