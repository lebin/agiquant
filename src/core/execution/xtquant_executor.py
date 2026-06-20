#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/xtquant_executor.py

"""
miniQMT 交易执行器（股票/基金/指数/期权）
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 xtquant ====================
try:
    from xtquant import xt_trader
    from xtquant.xt_type import StockAccount
    _XTQUANT_AVAILABLE = True
except ImportError:
    xt_trader = None
    StockAccount = None
    _XTQUANT_AVAILABLE = False
    logger.debug("xtquant 不可用，请安装: pip install xtquant")


class XtQuantExecutor(BaseExecutor):
    """miniQMT 交易执行器"""

    def __init__(self, account_id: str, password: str = None):
        self.account_id = account_id
        self.password = password
        self._connected = False

        if _XTQUANT_AVAILABLE:
            self._connect()
        else:
            logger.warning("xtquant 不可用，请安装: pip install xtquant")

    def _connect(self):
        """连接 miniQMT"""
        if not _XTQUANT_AVAILABLE:
            return

        try:
            xt_trader.connect(self.account_id, password=self.password)
            self._connected = True
            logger.info(f"miniQMT 交易连接成功 (account={self.account_id})")
        except Exception as e:
            logger.error(f"miniQMT 交易连接失败: {e}")
            self._connected = False

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': 'miniQMT 未连接'}

        try:
            acc = StockAccount(account or self.account_id)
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
        except Exception as e:
            logger.error(f"miniQMT 下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return False

        try:
            return xt_trader.cancel_order(order_id)
        except Exception as e:
            logger.error(f"miniQMT 撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        try:
            return xt_trader.query_stock_positions(self.account_id)
        except Exception as e:
            logger.error(f"miniQMT 获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("miniQMT 主动重连中...")
        self._connected = False
        self._connect()