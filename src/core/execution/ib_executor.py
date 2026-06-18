#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/ib_executor.py

from typing import Dict, Optional
import pandas as pd
import ib_insync as ib
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger


class IBExecutor(BaseExecutor):
    """盈透证券交易执行器"""

    def __init__(self, host: str = '127.0.0.1', port: int = 7497, client_id: int = 1, account: str = None):
        self.ib = ib.IB()
        self.account = account
        self.host = host
        self.port = port
        self.client_id = client_id
        self._connect()

    def _connect(self):
        try:
            self.ib.connect(self.host, self.port, clientId=self.client_id)
            if self.account is None:
                self.account = self.ib.whatIfOrder().account
            logger.info(f"盈透交易连接成功 (account={self.account})")
        except Exception as e:
            logger.error(f"盈透交易连接失败: {e}")
            raise

    def _get_contract(self, symbol: str) -> ib.Contract:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange.upper() == 'US':
                return ib.Stock(code, 'SMART', 'USD')
            elif exchange.upper() == 'HK':
                return ib.Stock(code, 'SEHK', 'HKD')
            elif exchange.upper() in ['SH', 'SZ']:
                return ib.Stock(code, 'SMART', 'CNY')
            elif exchange.upper() in ['SHFE', 'DCE', 'CZCE', 'CFFEX']:
                return ib.Future(code, exchange)
        return ib.Stock(symbol, 'SMART', 'USD')

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        contract = self._get_contract(stock_code)
        order = ib.Order()
        order.action = 'BUY'
        order.totalQuantity = order_volume
        order.orderType = 'LMT' if order_type == 'limit' else 'MKT'
        if order_type == 'limit':
            order.lmtPrice = price
        order.account = account or self.account

        trade = self.ib.placeOrder(contract, order)
        return {
            'order_id': str(trade.order.orderId),
            'status': 'submitted',
            'symbol': stock_code,
            'order_volume': order_volume,
            'price': price
        }

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        self.ib.cancelOrder(int(order_id))
        return True

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        positions = self.ib.positions()
        return pd.DataFrame([{
            'symbol': pos.contract.symbol,
            'quantity': pos.position,
            'avg_price': pos.avgCost,
            'market_price': pos.marketPrice,
            'unrealized_pnl': pos.unrealizedPNL
        } for pos in positions])