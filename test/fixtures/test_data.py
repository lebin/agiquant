#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/fixtures/test_data.py

#!/usr/bin/env python3
"""
测试数据 - 供所有测试使用
"""

# 测试品种代码
TEST_SYMBOLS = {
    'futures': 'rb2501.SHFE',
    'stock': '000001.SZ',
    'fund': '510050.SSE',
    'index': 'zs_000001'
}

# 测试日期范围
TEST_DATE_RANGE = {
    'start': '2025-01-01',
    'end': '2025-12-31'
}

# 测试订单参数
TEST_ORDER = {
    'symbol': 'rb2501.SHFE',
    'side': 'buy',
    'type': 'limit',
    'quantity': 10,
    'price': 3850.0
}

# 测试账户信息
TEST_ACCOUNT = {
    'account_id': 'test_account_001',
    'account_type': 'sim',
    'broker': 'CTP'
}

# 测试K线周期
TEST_PERIODS = ['1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w', '1M']

# 测试认证配置模板
TEST_AUTH_CONFIGS = {
    'tqsdk': {
        'username': 'test_user',
        'password': 'test_pass',
        'sim_mode': True
    },
    'myquant': {
        'token': 'test_token_12345'
    },
    'ctp': {
        'user_id': 'test_user',
        'password': 'test_pass',
        'broker_id': '9999',
        'td_address': '127.0.0.1:10100',
        'md_address': '127.0.0.1:10110'
    }
}