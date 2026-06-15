#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# core/utils/symbol_manager.py
from typing import Dict, Optional

class SymbolManager:
    """代码规范管理器"""
    
    def __init__(self):
        # 交易所映射
        self.exchange_mapping = {
            'SH': 'SH', 'SZ': 'SZ', 'BJ': 'BJ',
            'HK': 'HK', 'HGT': 'HGT', 'SGT': 'SGT',
            'SHFE': 'SHFE', 'DCE': 'DCE', 'CZCE': 'CZCE',
            'CFFEX': 'CFFEX', 'INE': 'INE', 'GFEX': 'GFEX',
        }
        
        # 市场类型
        self.stock_exchanges = ['SH', 'SZ', 'BJ', 'HK', 'HGT', 'SGT']
        self.futures_exchanges = ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']
        
    def parse_symbol(self, symbol: str) -> Dict:
        """解析代码"""
        if '.' not in symbol:
            raise ValueError(f"代码格式错误: {symbol}")
        code, exchange = symbol.split('.')
        exchange = exchange.upper()
        
        # 判断类型
        if exchange in self.stock_exchanges:
            symbol_type = 'stock'
            # 特殊判断：指数和基金
            if code.startswith('000') or code.startswith('399'):
                symbol_type = 'index'
            elif code.startswith('510') or code.startswith('159'):
                symbol_type = 'fund'
        elif exchange in self.futures_exchanges:
            symbol_type = 'futures'
        else:
            symbol_type = 'unknown'
            
        return {
            'code': code,
            'exchange': exchange,
            'full_symbol': symbol,
            'type': symbol_type
        }
    
    def to_tqsdk(self, symbol: str) -> str:
        """转换为 TqSdk 格式"""
        parsed = self.parse_symbol(symbol)
        if parsed['type'] != 'futures':
            raise ValueError(f"TqSdk 只支持期货: {symbol}")
        tqsdk_exchange = self.exchange_mapping.get(parsed['exchange'], parsed['exchange'])
        return f"{tqsdk_exchange}.{parsed['code']}"
    
    def to_xtquant(self, symbol: str) -> str:
        """转换为 miniQMT 格式"""
        return symbol
        
    def get_symbol_type(self, symbol: str) -> str:
        """获取品种类型"""
        return self.parse_symbol(symbol)['type']