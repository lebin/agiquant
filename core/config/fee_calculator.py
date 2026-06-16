#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/config/fee_calculator.py
"""
费用计算器
"""

from typing import Dict, Optional
from core.config.futures_config_manager import FuturesConfigManager
from core.utils.logger import logger


class FeeCalculator:
    """费用计算器"""
    
    def __init__(self):
        self.futures_manager = FuturesConfigManager()
        self.stock_fee_config = {
            'SH': {
                'commission_rate': 0.00025,
                'commission_min': 5.0,
                'stamp_tax_rate': 0.001,
                'transfer_fee_rate': 0.00002
            },
            'SZ': {
                'commission_rate': 0.00025,
                'commission_min': 5.0,
                'stamp_tax_rate': 0.001,
                'transfer_fee_rate': 0.00002
            }
        }
    
    def calculate_cost(self, symbol: str, quantity: float, price: float, side: str) -> Dict:
        """计算交易费用"""
        if '.' not in symbol:
            raise ValueError(f"无效的品种代码: {symbol}")
        
        exchange = symbol.split('.')[1].upper()
        
        if exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
            return self._calculate_futures_cost(symbol, quantity, price)
        elif exchange in ['SH', 'SZ', 'BJ', 'HK']:
            return self._calculate_stock_cost(symbol, quantity, price, side)
        else:
            raise ValueError(f"不支持的交易所: {exchange}")
    
    def _calculate_stock_cost(self, symbol: str, quantity: float, price: float, side: str) -> Dict:
        """计算股票交易费用"""
        exchange = symbol.split('.')[1].upper()
        config = self.stock_fee_config.get(exchange, self.stock_fee_config['SH'])
        
        trade_amount = quantity * price
        
        commission = trade_amount * config['commission_rate']
        commission = max(commission, config['commission_min'])
        
        stamp_tax = 0
        if side.lower() == 'sell':
            stamp_tax = trade_amount * config['stamp_tax_rate']
        
        transfer_fee = trade_amount * config['transfer_fee_rate']
        
        total_cost = commission + stamp_tax + transfer_fee
        
        return {
            'commission': round(commission, 2),
            'stamp_tax': round(stamp_tax, 2),
            'transfer_fee': round(transfer_fee, 2),
            'total_cost': round(total_cost, 2),
            'margin': 0
        }
    
    def _calculate_futures_cost(self, symbol: str, quantity: float, price: float) -> Dict:
        """计算期货交易费用"""
        config = self.futures_manager.get_config(symbol)
        if not config:
            logger.warning(f"未找到期货配置: {symbol}，使用默认值")
            return self._default_futures_cost(symbol, quantity, price)
        
        contract_multiplier = config.get('contract_multiplier', 10)
        trade_amount = quantity * price * contract_multiplier
        
        commission_type = config.get('commission', {}).get('type', 'fixed')
        commission_value = config.get('commission', {}).get('value', 0)
        
        if commission_type == 'fixed':
            commission = quantity * commission_value
        else:
            commission = trade_amount * commission_value
        
        margin_rate = config.get('margin_rate', 0.10)
        margin = trade_amount * margin_rate
        
        return {
            'commission': round(commission, 2),
            'stamp_tax': 0,
            'transfer_fee': 0,
            'total_cost': round(commission, 2),
            'margin': round(margin, 2)
        }
    
    def _default_futures_cost(self, symbol: str, quantity: float, price: float) -> Dict:
        """默认期货费用计算"""
        trade_amount = quantity * price * 10
        commission = quantity * 5
        margin = trade_amount * 0.10
        
        return {
            'commission': commission,
            'stamp_tax': 0,
            'transfer_fee': 0,
            'total_cost': commission,
            'margin': margin
        }
    
    def calculate_futures_cost(self, symbol: str, quantity: float, price: float) -> Dict:
        """计算期货保证金（兼容旧接口）"""
        return self._calculate_futures_cost(symbol, quantity, price)
    
    def get_margin_rate(self, symbol: str) -> float:
        """获取保证金率"""
        config = self.futures_manager.get_config(symbol)
        return config.get('margin_rate', 0.10) if config else 0.10
    
    def get_commission(self, symbol: str, quantity: float, price: float) -> float:
        """获取手续费"""
        result = self._calculate_futures_cost(symbol, quantity, price)
        return result.get('commission', 0)