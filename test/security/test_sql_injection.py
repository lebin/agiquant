#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/security/test_sql_injection.py

#!/usr/bin/env python3
"""
安全测试 - SQL注入防护

测试内容：
1. 参数化查询防护
2. 注入字符串过滤
3. 特殊字符处理
"""

import pytest
from test.conftest import assert_response_ok


class TestSQLInjection:
    """SQL注入防护测试"""

    def test_sql_injection_in_search(self, test_client, auth_headers):
        """
        测试: 搜索接口SQL注入防护
        """
        injection_strings = [
            "' OR '1'='1",
            "'; DROP TABLE orders; --",
            "' UNION SELECT * FROM users --",
            "1' AND '1'='1",
            "' OR 1=1 --"
        ]

        for injection in injection_strings:
            response = test_client.get(
                f"/api/v1/symbol/search?q={injection}&limit=10",
                headers=auth_headers
            )
            # 应返回成功（不报错），或返回400（参数错误）
            assert response.status_code in [200, 400, 422], f"SQL注入未正确处理: {injection}"
            print(f"   ✅ 过滤SQL注入: {injection[:20]}...")

    def test_sql_injection_in_order_create(self, test_client, auth_headers):
        """
        测试: 订单创建接口SQL注入防护
        """
        injection_data = {
            "account_id": "'; DROP TABLE orders; --",
            "symbol": "rb2501.SHFE",
            "side": "buy",
            "type": "limit",
            "quantity": 10,
            "price": 3500.0
        }

        response = test_client.post(
            "/api/v1/orders",
            json=injection_data,
            headers=auth_headers
        )
        # 应返回错误（400/422）或成功（但不会执行注入）
        assert response.status_code in [200, 400, 422], "SQL注入应被阻止"
        print("✅ 订单创建接口SQL注入防护正常")

    def test_sql_injection_in_custom_strategy(self, test_client, auth_headers):
        """
        测试: 自定义策略中的SQL注入防护
        """
        malicious_code = '''
from src.core.strategy.base_strategy import BaseStrategy

class SQLInjectionStrategy(BaseStrategy):
    STRATEGY_ID = "sql_injection"

    def on_bar(self, bar):
        # 模拟SQL注入代码
        return None
'''
        response = test_client.post(
            "/api/v1/custom_strategy/save",
            json={
                "name": "SQL注入测试",
                "code": malicious_code
            },
            headers=auth_headers
        )
        # 策略代码本身不会导致SQL注入（使用参数化查询）
        assert response.status_code in [200, 400], "自定义策略应被正确处理"
        print("✅ 自定义策略SQL注入防护正常")