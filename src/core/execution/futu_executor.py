#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
富途证券交易执行器（港股/美股/A股）
"""

from typing import Dict, Optional
import pandas as pd
from futu import OpenSecTradeContext, TrdMarket, OrderSide, OrderType, TimeInForce
from core.execution.base_executor import BaseExecutor
from core.utils.logger import logger

class FutuExecutor(BaseExecutor):
    """富途证券交易执行器"""
    
    def __init__(self, host: str = '127.0.0.1', port: int = 11111, trd_market: str = 'HK'):
        self.trade_ctx = OpenSecTradeContext(host, port)
        self.trd_market = TrdMarket(trd_market)
        logger.info(f"富途交易连接成功 (host={host}:{port})")
        
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        futu_symbol = self._to_futu_code(stock_code)
        side = OrderSide.BUY  # 实际需根据策略传入
        order_type_enum = OrderType.NORMAL if order_type == 'limit' else OrderType.MARKET
        
        ret, data = self.trade_ctx.place_order(
            code=futu_symbol,
            trd_market=self.trd_market,
            price=price,
            qty=order_volume,
            side=side,
            order_type=order_type_enum,
            time_in_force=TimeInForce.DAY
        )
        if ret != 0:
            logger.error(f"富途下单失败: {data}")
            return {'status': 'failed', 'error': data}
            
        return {
            'order_id': data.order_id,
            'status': 'submitted',
            'symbol': stock_code,
            'order_volume': order_volume,
            'price': price
        }
        
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        ret, data = self.trade_ctx.modify_order(order_id=order_id, modify_type='cancel')
        return ret == 0
        
    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        ret, data = self.trade_ctx.position_list_query()
        if ret != 0:
            return pd.DataFrame()
        return data.to_pd()
        
    def _to_futu_code(self, symbol: str) -> str:
        if '.' in symbol:
            code, exchange = symbol.split('.')
            if exchange == 'US':
                return f"US.{code}"
            elif exchange == 'HK':
                return f"HK.{code}"
            elif exchange == 'SH':
                return f"SH.{code}"
            elif exchange == 'SZ':
                return f"SZ.{code}"
        return symbol