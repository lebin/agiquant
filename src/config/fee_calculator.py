#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/fee_calculator.py

"""
费用计算器

功能：
1. 计算股票交易费用（佣金、印花税、过户费）
2. 计算期货交易费用（手续费、保证金）
3. 根据品种自动识别计算方式

设计原则：
- 不依赖任何第三方数据源 SDK
- 股票费用使用固定费率配置
- 期货费用从 FuturesConfigManager 读取配置
"""

from typing import Dict
from src.config.futures_config_manager import FuturesConfigManager
from src.core.utils.logger import logger


class FeeCalculator:
    """费用计算器"""

    def __init__(self):
        """初始化费用计算器"""
        self.futures_manager = FuturesConfigManager()

        # 股票费用配置（A股）
        # 参考标准：佣金万2.5，印花税千1（卖出），过户费万0.2
        self.stock_fee_config = {
            'SH': {
                'commission_rate': 0.00025,      # 佣金费率 万2.5
                'commission_min': 5.0,            # 最低佣金 5元
                'stamp_tax_rate': 0.001,          # 印花税率 千1（仅卖出）
                'transfer_fee_rate': 0.00002,     # 过户费率 万0.2
            },
            'SZ': {
                'commission_rate': 0.00025,
                'commission_min': 5.0,
                'stamp_tax_rate': 0.001,
                'transfer_fee_rate': 0.00002,
            },
            'BJ': {
                'commission_rate': 0.00025,
                'commission_min': 5.0,
                'stamp_tax_rate': 0.001,
                'transfer_fee_rate': 0.00002,
            }
        }

    # ==================== 主入口 ====================

    def calculate_cost(self, symbol: str, quantity: float, price: float, side: str) -> Dict:
        """
        计算交易费用（自动识别品种类型）

        Args:
            symbol: 品种代码（如 '000001.SZ', 'rb2401.SHFE'）
            quantity: 交易数量
            price: 交易价格
            side: 交易方向（'buy' 或 'sell'）

        Returns:
            费用明细字典，包含：
                - commission: 佣金/手续费
                - stamp_tax: 印花税（股票）
                - transfer_fee: 过户费（股票）
                - total_cost: 总费用
                - margin: 保证金（期货）

        Raises:
            ValueError: 不支持的交易所
        """
        if '.' not in symbol:
            raise ValueError(f"无效的品种代码: {symbol}")

        exchange = symbol.split('.')[1].upper()

        # 判断是否为期货交易所
        futures_exchanges = ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']

        if exchange in futures_exchanges:
            return self._calculate_futures_cost(symbol, quantity, price)
        elif exchange in ['SH', 'SZ', 'BJ']:
            return self._calculate_stock_cost(symbol, quantity, price, side)
        else:
            raise ValueError(f"不支持的交易所: {exchange}")

    # ==================== 股票费用计算 ====================

    def _calculate_stock_cost(self, symbol: str, quantity: float, price: float, side: str) -> Dict:
        """
        计算股票交易费用（A股）

        费用组成：
            - 佣金：成交金额 × 佣金费率，最低5元
            - 印花税：成交金额 × 印花税率（仅卖出）
            - 过户费：成交金额 × 过户费率

        Args:
            symbol: 股票代码
            quantity: 交易数量（股）
            price: 交易价格
            side: 交易方向（'buy' 或 'sell'）

        Returns:
            费用明细字典
        """
        exchange = symbol.split('.')[1].upper()
        config = self.stock_fee_config.get(exchange, self.stock_fee_config['SH'])

        trade_amount = quantity * price

        # 佣金（双向收取）
        commission = trade_amount * config['commission_rate']
        commission = max(commission, config['commission_min'])

        # 印花税（仅卖出收取）
        stamp_tax = 0
        if side.lower() == 'sell':
            stamp_tax = trade_amount * config['stamp_tax_rate']

        # 过户费（双向收取）
        transfer_fee = trade_amount * config['transfer_fee_rate']

        # 总费用
        total_cost = commission + stamp_tax + transfer_fee

        return {
            'commission': round(commission, 2),
            'stamp_tax': round(stamp_tax, 2),
            'transfer_fee': round(transfer_fee, 2),
            'total_cost': round(total_cost, 2),
            'margin': 0
        }

    # ==================== 期货费用计算 ====================

    def _calculate_futures_cost(self, symbol: str, quantity: float, price: float) -> Dict:
        """
        计算期货交易费用

        费用组成：
            - 手续费：按手固定或按成交金额比例
            - 保证金：成交金额 × 保证金比率

        Args:
            symbol: 期货合约代码
            quantity: 交易数量（手）
            price: 交易价格

        Returns:
            费用明细字典
        """
        config = self.futures_manager.get_config(symbol)

        if not config:
            logger.warning(f"未找到期货配置: {symbol}，使用默认值")
            return self._default_futures_cost(symbol, quantity, price)

        # 获取合约乘数
        contract_multiplier = self.futures_manager.get_contract_multiplier(symbol)
        trade_amount = quantity * price * contract_multiplier

        # 计算手续费
        fee_type = config.get('fee_type', 0)      # 0=按手, 1=按比例
        fee_rate = config.get('fee_rate', 0)

        if fee_type == 0:  # 按手收取
            commission = quantity * fee_rate
        else:              # 按比例收取
            commission = trade_amount * fee_rate

        # 计算保证金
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
        """
        默认期货费用计算（当配置不存在时使用）

        使用默认参数：合约乘数10，保证金率10%，手续费5元/手
        """
        trade_amount = quantity * price * 10
        commission = quantity * 5
        margin = trade_amount * 0.10

        return {
            'commission': round(commission, 2),
            'stamp_tax': 0,
            'transfer_fee': 0,
            'total_cost': round(commission, 2),
            'margin': round(margin, 2)
        }

    # ==================== 便捷接口 ====================

    def calculate_futures_cost(self, symbol: str, quantity: float, price: float) -> Dict:
        """计算期货保证金（便捷接口）"""
        return self._calculate_futures_cost(symbol, quantity, price)

    def get_margin_rate(self, symbol: str) -> float:
        """获取保证金率"""
        config = self.futures_manager.get_config(symbol)
        return config.get('margin_rate', 0.10) if config else 0.10

    def get_commission(self, symbol: str, quantity: float, price: float) -> float:
        """获取手续费"""
        result = self._calculate_futures_cost(symbol, quantity, price)
        return result.get('commission', 0)