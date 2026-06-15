#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
miniQMT 交易执行器（股票/基金/指数/期权）
"""

from typing import Dict, Optional
import pandas as pd
from xtquant import xt_trader
from xtquant.xt_type import StockAccount
from core.execution.base_executor import BaseExecutor
from core.utils.logger import logger

class XtQuantExecutor(BaseExecutor):
    """miniQMT 交易执行器"""
    
    def __init__(self, account_id: str, password: str = None):
        self.account_id = account_id
        self.password = password
        self._connect()
        
    def _connect(self):
        """连接 miniQMT"""
        xt_trader.connect(self.account_id, password=self.password)
        logger.info(f"miniQMT 交易连接成功 (account={self.account_id})")
        
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        acc = StockAccount(account)
        order = xt_trader.order_stock(
            account=acc,
            stock_code=stock_code,
            order_type=order_type,
            order_volume=order_volume,
            price=price,
            strategy_name="quant_strategy"
        )
        return {
            'order_id': order.order_id,
            'status': 'submitted',
            'symbol': stock_code,
            'order_volume': order_volume,
            'price': price
        }
        
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        return xt_trader.cancel_order(order_id)
        
    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        return xt_trader.query_stock_positions(self.account_id)