#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
TqSdk 交易执行器（期货）
"""

from typing import Dict, Optional
import pandas as pd
from tqsdk import TqApi, TqAuth, TqSim, TqAccount
from core.execution.base_executor import BaseExecutor
from core.utils.symbol_manager import SymbolManager
from core.utils.logger import logger

class TqSdkExecutor(BaseExecutor):
    """TqSdk 交易执行器（期货）"""
    
    def __init__(self, username: str, password: str, account_id: Optional[str] = None, sim_mode: bool = True):
        self.username = username
        self.password = password
        self.account_id = account_id
        self.sim_mode = sim_mode
        self.symbol_manager = SymbolManager()
        self._api = None
        self._connect()
        
    def _connect(self):
        """建立连接"""
        auth = TqAuth(self.username, self.password)
        if self.sim_mode:
            self._api = TqApi(TqSim(), auth=auth)
        else:
            if not self.account_id:
                raise ValueError("实盘模式必须提供 account_id")
            self._api = TqApi(TqAccount(self.account_id), auth=auth)
        logger.info(f"TqSdk 交易连接成功 (sim_mode={self.sim_mode})")
        
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        tqsdk_symbol = self.symbol_manager.to_tqsdk(stock_code)
        direction = "BUY"  # 实际需根据策略传入
        
        try:
            tq_order = self._api.insert_order(
                symbol=tqsdk_symbol,
                direction=direction,
                offset="OPEN",
                volume=order_volume,
                limit_price=price if order_type == 'limit' else 0,
                order_type="LIMIT" if order_type == 'limit' else "MARKET"
            )
            return {
                'order_id': tq_order.order_id,
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }
        except Exception as e:
            logger.error(f"TqSdk 下单失败: {e}")
            raise
            
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        try:
            self._api.cancel_order(order_id)
            return True
        except Exception:
            return False
            
    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        positions = self._api.get_position()
        return positions.to_df()