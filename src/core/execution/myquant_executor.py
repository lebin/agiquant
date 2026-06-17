#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
MyQuant 交易执行器（股票/基金）
"""

from typing import Dict, Optional
import pandas as pd
import myquant as mq
from core.execution.base_executor import BaseExecutor
from core.utils.logger import logger

class MyQuantExecutor(BaseExecutor):
    """MyQuant 交易执行器"""
    
    def __init__(self, username: str, password: str, account_id: str):
        self.username = username
        self.password = password
        self.account_id = account_id
        self._connect()
        
    def _connect(self):
        """连接 MyQuant"""
        mq.login(self.username, self.password)
        logger.info(f"MyQuant 交易连接成功 (account={self.account_id})")
        
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        acc = mq.get_account(self.account_id)
        result = acc.order(
            symbol=stock_code,
            quantity=order_volume,
            price=price if order_type == 'limit' else None,
            order_type=order_type
        )
        return {
            'order_id': result['order_id'],
            'status': 'submitted',
            'symbol': stock_code,
            'order_volume': order_volume,
            'price': price
        }
        
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        return mq.cancel_order(order_id)
        
    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        return mq.get_positions(self.account_id)