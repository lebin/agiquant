#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/myquant_executor.py

"""
MyQuant 交易执行器（股票/基金）
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 myquant ====================
try:
    import myquant as mq
    _MYQUANT_AVAILABLE = True
except ImportError:
    mq = None
    _MYQUANT_AVAILABLE = False
    logger.debug("myquant 不可用，请安装: pip install myquant")


class MyQuantExecutor(BaseExecutor):
    """MyQuant 交易执行器"""

    def __init__(self, username: str, password: str, account_id: str):
        self.username = username
        self.password = password
        self.account_id = account_id
        self._connected = False

        if _MYQUANT_AVAILABLE:
            self._connect()
        else:
            logger.warning("myquant 不可用，请安装: pip install myquant")

    def _connect(self):
        """连接 MyQuant"""
        if not _MYQUANT_AVAILABLE:
            return

        try:
            mq.login(self.username, self.password)
            self._connected = True
            logger.info(f"MyQuant 交易连接成功 (account={self.account_id})")
        except Exception as e:
            logger.error(f"MyQuant 交易连接失败: {e}")
            self._connected = False

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': 'MyQuant 未连接'}

        try:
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
        except Exception as e:
            logger.error(f"MyQuant 下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return False

        try:
            return mq.cancel_order(order_id)
        except Exception as e:
            logger.error(f"MyQuant 撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        try:
            return mq.get_positions(self.account_id)
        except Exception as e:
            logger.error(f"MyQuant 获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("MyQuant 主动重连中...")
        self._connected = False
        self._connect()