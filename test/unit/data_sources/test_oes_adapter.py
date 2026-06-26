#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_oes_adapter.py

"""
宽睿OES数据源适配器测试

覆盖功能：
1. 无配置初始化
2. host + port + user_id + password认证
3. 历史K线（不支持）
4. 实时行情获取
5. 健康检查
6. 重连
7. Socket通信
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.oes_adapter import OESAdapter
from test.fixtures.test_data import TEST_SYMBOLS


class TestOESAdapter:
    """宽睿OES数据源适配器测试"""

    def test_init(self):
        """测试: 初始化"""
        ds = OESAdapter(
            host='127.0.0.1',
            port=9000,
            user_id='test_user',
            password='test_pass'
        )
        assert ds.host == '127.0.0.1', "host应匹配"
        assert ds.port == 9000, "port应匹配"
        assert ds.user_id == 'test_user', "user_id应匹配"
        assert ds.password == 'test_pass', "password应匹配"
        assert ds._connected is False, "应未连接"
        print("✅ 初始化成功")

    def test_get_history_unsupported(self):
        """测试: 历史数据（OES不支持）"""
        ds = OESAdapter('127.0.0.1', 9000, 'test', 'test')
        df = ds.get_history(TEST_SYMBOLS['stock'], '1d')
        assert df.empty, "OES应返回空DataFrame"
        print("✅ 历史数据不支持处理正确")

    @patch('socket.socket')
    def test_get_full_tick(self, mock_socket):
        """测试: 获取实时行情"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        # 设置recv按调用顺序返回不同值: 先登录响应，再行情响应
        mock_sock.recv.side_effect = [
            b'{"status": "success"}',
            b'{"last_price": 11.5, "bid_price": 11.49, "ask_price": 11.51, "volume": 5000000, "high": 11.6, "low": 11.4, "open": 11.5, "close": 11.5}'
        ]

        ds = OESAdapter('127.0.0.1', 9000, 'test', 'test')
        ds._socket = mock_sock
        ds._login_success = True
        ds._connected = True

        result = ds.get_full_tick([TEST_SYMBOLS['stock']])
        assert TEST_SYMBOLS['stock'] in result, "应包含品种"
        tick = result[TEST_SYMBOLS['stock']]
        assert tick is not None, "行情数据不应为空"
        print("✅ 实时行情获取成功")

    @patch('socket.socket')
    def test_check_health(self, mock_socket):
        """测试: 健康检查"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        mock_sock.recv.return_value = b'{"status": "pong"}'

        ds = OESAdapter('127.0.0.1', 9000, 'test', 'test')
        ds._connected = True
        ds._login_success = True
        ds._socket = mock_sock

        result = ds.check_health()
        assert result is True, "健康检查应返回True"
        print("✅ 健康检查正确")

    @patch('socket.socket')
    def test_reconnect(self, mock_socket):
        """测试: 重连"""
        mock_sock = MagicMock()
        mock_socket.return_value = mock_sock
        # 模拟登录响应
        mock_sock.recv.return_value = b'{"status": "success"}'

        ds = OESAdapter('127.0.0.1', 9000, 'test', 'test')
        ds._connected = True
        ds._login_success = True
        ds._socket = mock_sock

        ds.reconnect()
        # 重连会先重置状态，然后调用 _ensure_connected 重新连接
        # mock 环境下登录成功，_connected 和 _login_success 恢复为 True
        assert ds._connected is True, "重连后应恢复连接状态"
        assert ds._login_success is True, "重连后应恢复登录状态"
        print("✅ 重连成功")

    def test_is_stock(self):
        """测试: 股票判断"""
        ds = OESAdapter('127.0.0.1', 9000, 'test', 'test')
        assert ds._is_stock('000001.SZ') is True, "深股应识别为股票"
        assert ds._is_stock('600000.SH') is True, "沪股应识别为股票"
        assert ds._is_stock('rb2501.SHFE') is False, "期货应识别为非股票"
        print("✅ 股票判断成功")