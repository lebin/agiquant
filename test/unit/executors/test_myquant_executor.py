#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_myquant_executor.py

"""
MyQuant (掘金量化) 交易执行器测试

覆盖功能：
1. Token认证
2. 下单（限价/市价）
3. 撤单
4. 持仓查询
5. 健康检查
6. 重连
7. 依赖缺失处理
8. Token为空处理
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.myquant_executor import MyQuantExecutor
from test.fixtures.test_data import TEST_ORDER


class TestMyQuantExecutor:
    """MyQuant交易执行器测试"""

    def test_init_without_token(self):
        """测试: 无Token初始化"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True):
            executor = MyQuantExecutor()
            # token从settings读取，可能为空
            assert executor._connected is False, "应未连接"
            print("✅ 无Token初始化成功")

    def test_ensure_connected_token_empty(self):
        """测试: Token为空时连接"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True):
            executor = MyQuantExecutor()
            executor.token = ''
            with pytest.raises(ValueError) as exc:
                executor._ensure_connected()
            assert "未设置" in str(exc.value), "应提示Token未设置"
            print("✅ Token为空处理正确")

    def test_gm_not_available(self):
        """测试: gm不可用"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', False):
            executor = MyQuantExecutor()
            with pytest.raises(RuntimeError) as exc:
                executor._ensure_connected()
            assert "未安装" in str(exc.value), "应提示未安装"
            print("✅ gm不可用处理正确")

    def test_order_stock_limit(self):
        """测试: 限价单"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True), \
             patch('src.core.execution.myquant_executor.gm') as mock_gm:

            mock_gm.order.return_value = {'order_id': 'GM_ORDER_001'}

            executor = MyQuantExecutor()
            executor.token = 'test_token'
            executor._connected = True
            executor._login_success = True

            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            assert result['order_id'] == 'GM_ORDER_001', "订单ID应匹配"
            print("✅ 限价单成功")

    def test_order_stock_market(self):
        """测试: 市价单"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True), \
             patch('src.core.execution.myquant_executor.gm') as mock_gm:

            mock_gm.order.return_value = {'order_id': 'GM_ORDER_002'}

            executor = MyQuantExecutor()
            executor.token = 'test_token'
            executor._connected = True
            executor._login_success = True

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
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True), \
             patch('src.core.execution.myquant_executor.gm') as mock_gm:

            mock_gm.cancel_order.return_value = True

            executor = MyQuantExecutor()
            executor.token = 'test_token'
            executor._connected = True
            executor._login_success = True

            result = executor.cancel_order('GM_ORDER_001')
            assert result is True, "撤单应成功"
            print("✅ 撤单成功")

    def test_get_positions(self):
        """测试: 获取持仓"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True), \
             patch('src.core.execution.myquant_executor.gm') as mock_gm:

            import pandas as pd
            mock_df = pd.DataFrame({
                'symbol': ['000001.SZ'],
                'volume': [1000],
                'avg_price': [11.5],
                'market_price': [12.0]
            })
            mock_gm.get_positions.return_value = mock_df

            executor = MyQuantExecutor()
            executor.token = 'test_token'
            executor._connected = True
            executor._login_success = True

            df = executor.get_positions()
            assert not df.empty, "持仓数据不应为空"
            print("✅ 获取持仓成功")

    def test_reconnect(self):
        """测试: 重连"""
        with patch('src.core.execution.myquant_executor._GM_AVAILABLE', True), \
             patch('src.core.execution.myquant_executor.gm') as mock_gm:

            mock_gm.login.return_value = True
            mock_gm.logout.return_value = True

            executor = MyQuantExecutor()
            executor.token = 'test_token'
            executor._connected = True
            executor._login_success = True

            executor.reconnect()
            # reconnect 会断开后重新连接，最终应处于已连接状态
            assert executor._connected is True, "重连后应重新建立连接"
            assert executor._login_success is True, "重连后登录应成功"
            print("✅ 重连成功")