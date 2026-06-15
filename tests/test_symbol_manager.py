#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
代码管理器测试
"""

from core.utils.symbol_manager import SymbolManager

def test_symbol_manager():
    """测试代码管理器"""
    manager = SymbolManager()
    
    test_cases = [
        ('000001.SZ', 'stock'),
        ('600000.SH', 'stock'),
        ('920000.BJ', 'stock'),
        ('0700.HK', 'stock_hk'),
        ('600000.HGT', 'stock_hk_connect'),
        ('rb2401.SHFE', 'futures'),
        ('m2401.DCE', 'futures'),
        ('TA401.CZCE', 'futures'),
        ('IF2401.CFFEX', 'futures'),
        ('sc2401.INE', 'futures'),
        ('lc2401.GFEX', 'futures')
    ]
    
    for symbol, expected_type in test_cases:
        parsed = manager.parse_symbol(symbol)
        assert parsed['type'] == expected_type, f"类型识别错误: {symbol}"
        print(f"✅ {symbol} → {parsed['type']}")
    
    print("所有测试通过！")

if __name__ == "__main__":
    test_symbol_manager()