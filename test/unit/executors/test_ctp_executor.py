#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/executors/test_ctp_executor.py

#!/usr/bin/env python3
"""
CTP 交易执行器测试

覆盖功能：
1. 多版本支持
2. 下单
3. 撤单
4. 持仓查询
5. 资金查询
6. 穿透式监管
7. 健康检查
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.execution.ctp_executor import CTPExecutor
from test.fixtures.test_data import TEST_ORDER


class TestCTPExecutor:
    """CTP交易执行器测试"""

    def test_init_with_config(self):
        """测试: 带配置初始化"""
        config = {
            'td_address': '127.0.0.1:10100',
            'broker_id': '9999',
            'user_id': 'test_user',
            'password': 'test_pass'
        }
        executor = CTPExecutor(config=config)
        assert executor._td_address == '127.0.0.1:10100', "交易地址应匹配"
        assert executor._broker_id == '9999', "经纪商代码应匹配"
        print("✅ 带配置初始化成功")

    def test_version_detection(self):
        """测试: 版本检测"""
        with patch('src.core.execution.ctp_executor._CTP_STD_AVAILABLE', True):
            executor = CTPExecutor()
            assert executor._ctp_version == CTPExecutor.CTP_STD, "应选择标准版"
            print("✅ 版本检测成功")

    def test_penetration_mode(self):
        """测试: 穿透式监管"""
        config = {
            'td_address': '127.0.0.1:10100',
            'broker_id': '9999',
            'user_id': 'test_user',
            'password': 'test_pass',
            'app_id': 'test_app_id',
            'auth_code': 'test_auth_code'
        }
        executor = CTPExecutor(config=config)
        assert executor._app_id == 'test_app_id', "APP ID应匹配"
        assert executor._auth_code == 'test_auth_code', "认证码应匹配"
        print("✅ 穿透式监管配置成功")

    def test_order_stock(self):
        """测试: 下单"""
        with patch('src.core.execution.ctp_executor._CTP_AVAILABLE', True), \
             patch('src.core.execution.ctp_executor.td_std') as mock_td:

            mock_api = MagicMock()
            mock_td.CThostFtdcTraderApi.CreateFtdcTraderApi.return_value = mock_api

            executor = CTPExecutor(config={'td_address': '127.0.0.1:10100'})
            # 模拟登录成功
            executor._login_success = True
            executor._connected = True

            result = executor.order_stock(
                account='test_account',
                stock_code=TEST_ORDER['symbol'],
                order_type='limit',
                order_volume=TEST_ORDER['quantity'],
                price=TEST_ORDER['price']
            )

            assert result['status'] == 'submitted', "订单应提交"
            mock_api.ReqOrderInsert.assert_called_once()
            print("✅ 下单成功")

    def test_cancel_order(self):
        """测试: 撤单"""
        with patch('src.core.execution.ctp_executor._CTP_AVAILABLE', True), \
             patch('src.core.execution.ctp_executor.td_std') as mock_td:

            mock_api = MagicMock()
            mock_td.CThostFtdcTraderApi.CreateFtdcTraderApi.return_value = mock_api

            executor = CTPExecutor(config={'td_address': '127.0.0.1:10100'})
            executor._login_success = True
            executor._connected = True

            result = executor.cancel_order('CTP_ORDER_001')
            assert result is True, "撤单应成功"
            mock_api.ReqOrderAction.assert_called_once()
            print("✅ 撤单成功")

    def test_get_account_info(self):
        """测试: 获取账户资金"""
        with patch('src.core.execution.ctp_executor._CTP_AVAILABLE', True), \
             patch('src.core.execution.ctp_executor.td_std') as mock_td:

            mock_api = MagicMock()
            mock_td.CThostFtdcTraderApi.CreateFtdcTraderApi.return_value = mock_api

            executor = CTPExecutor(config={'td_address': '127.0.0.1:10100'})
            executor._login_success = True
            executor._connected = True

            info = executor.get_account_info()
            mock_api.ReqQryTradingAccount.assert_called_once()
            print("✅ 获取账户资金成功")