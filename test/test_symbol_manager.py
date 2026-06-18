#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/test_symbol_manager.py

import unittest
from src.core.utils.symbol_manager import SymbolManager


class TestSymbolManager(unittest.TestCase):
    """测试代码管理器"""

    def setUp(self):
        self.manager = SymbolManager()

    def test_parse_symbol(self):
        test_cases = [
            ('000001.SZ', 'stock'),
            ('600000.SH', 'stock'),
            ('920000.BJ', 'stock'),
            ('0700.HK', 'stock_hk'),
            ('rb2401.SHFE', 'futures'),
            ('m2401.DCE', 'futures'),
            ('TA401.CZCE', 'futures'),
            ('IF2401.CFFEX', 'futures'),
        ]
        for symbol, expected_type in test_cases:
            with self.subTest(symbol=symbol):
                parsed = self.manager.parse_symbol(symbol)
                self.assertEqual(parsed['type'], expected_type)


def test_symbol_manager():
    """独立测试函数"""
    manager = SymbolManager()

    test_cases = [
        ('000001.SZ', 'stock'),
        ('600000.SH', 'stock'),
        ('920000.BJ', 'stock'),
        ('0700.HK', 'stock_hk'),
        ('rb2401.SHFE', 'futures'),
        ('m2401.DCE', 'futures'),
        ('TA401.CZCE', 'futures'),
        ('IF2401.CFFEX', 'futures'),
    ]

    for symbol, expected_type in test_cases:
        parsed = manager.parse_symbol(symbol)
        assert parsed['type'] == expected_type, f"类型识别错误: {symbol}"
        print(f"✅ {symbol} → {parsed['type']}")

    print("所有测试通过！")


if __name__ == "__main__":
    unittest.main()