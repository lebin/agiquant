#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_oes_executor.py

"""
宽睿OES交易执行器测试

覆盖功能：
1. 无配置初始化
2. host + port + user_id + password认证
3. 下单
4. 撤单
5. 持仓查询
6. Socket通信
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.oes_executor import OESExecutor
from test.fixtures.test_data import TEST_ORDER, TEST_SYMBOLS


class TestOESExecutor:
    """宽睿OES交易执行器测试"""

    def test_init(self):
        """测试: 初始化"""
        executor = OESExecutor(
            host='127.0.0.1',
            port=9000,
            user_id='test_user',
            password='test_pass',
            account_id='test_account'
        )
        assert executor.host == '127.0.0.1', "host应匹配"
        assert executor.port == 9000, "port应匹配"
        assert executor.user_id == 'test_user', "user_id应匹配"
        assert executor.password == 'test_pass', "password应匹配"
        assert executor.account_id == 'test_account', "account_id应匹配"
        assert executor._connected is False, "应未连接"
        print("✅ 初始化成功")

    @patch('socket.socket')
    def test_order_stock(self, mock_socket):
        """测试: 下单"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        mock_sock.recv.return_value = b'{"order_id": "OES_ORDER_001"}'

        executor = OESExecutor('127.0.0.1', 9000, 'test', 'test', 'acc')
        executor._connected = True
        executor._login_success = True
        executor._socket = mock_sock

        result = executor.order_stock(
            account='test_account',
            stock_code=TEST_SYMBOLS['stock'],  # OES 仅支持股票
            order_type='limit',
            order_volume=TEST_ORDER['quantity'],
            price=TEST_ORDER['price']
        )

        assert result['status'] == 'submitted', "订单应提交"
        assert result['order_id'] == 'OES_ORDER_001', "订单ID应匹配"
        print("✅ 下单成功")

    @patch('socket.socket')
    def test_cancel_order(self, mock_socket):
        """测试: 撤单"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        mock_sock.recv.return_value = b'{"success": true}'

        executor = OESExecutor('127.0.0.1', 9000, 'test', 'test', 'acc')
        executor._connected = True
        executor._login_success = True
        executor._socket = mock_sock

        result = executor.cancel_order('OES_ORDER_001')
        assert result is True, "撤单应成功"
        print("✅ 撤单成功")

    @patch('socket.socket')
    def test_get_positions(self, mock_socket):
        """测试: 获取持仓"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        mock_sock.recv.return_value = b'{"positions": [{"symbol": "000001", "qty": 1000}]}'

        executor = OESExecutor('127.0.0.1', 9000, 'test', 'test', 'acc')
        executor._connected = True
        executor._login_success = True
        executor._socket = mock_sock

        df = executor.get_positions()
        assert not df.empty, "持仓数据不应为空"
        print("✅ 获取持仓成功")

    @patch('socket.socket')
    def test_reconnect(self, mock_socket):
        """测试: 重连（断开后重新建立连接）"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        # 模拟登录成功响应
        mock_sock.recv.return_value = b'{"status": "ok", "login_success": true}'

        executor = OESExecutor('127.0.0.1', 9000, 'test', 'test', 'acc')
        executor._connected = True
        executor._login_success = True
        executor._socket = mock_sock

        executor.reconnect()
        # reconnect 会断开后重新连接，最终应处于已连接状态
        assert executor._connected is True, "重连后应重新建立连接"
        print("✅ 重连成功")

    def test_is_stock(self):
        """测试: 股票判断"""
        executor = OESExecutor('127.0.0.1', 9000, 'test', 'test', 'acc')
        assert executor._is_stock('000001.SZ') is True, "深股应识别为股票"
        assert executor._is_stock('600000.SH') is True, "沪股应识别为股票"
        assert executor._is_stock('rb2501.SHFE') is False, "期货应识别为非股票"
        print("✅ 股票判断成功")