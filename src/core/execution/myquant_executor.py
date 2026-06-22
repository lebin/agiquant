#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/myquant_executor.py

"""
MyQuant (掘金量化 gm) 交易执行器（股票/基金/期货/期权）
认证方式: token
支持市场: 股票、基金、期货、期权
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 gm (掘金量化) ====================
try:
    import gm
    _MYQUANT_AVAILABLE = True
except ImportError:
    gm = None
    _MYQUANT_AVAILABLE = False
    logger.debug("gm (掘金量化) 不可用，请安装: pip install gm")


class MyQuantExecutor(BaseExecutor):
    """MyQuant (掘金量化) 交易执行器"""

    def __init__(self, token: str):
        """
        初始化掘金量化交易执行器
        
        Args:
            token: 掘金量化 API Token
        """
        self.token = token
        self._connected = False

        if _MYQUANT_AVAILABLE:
            self._connect()
        else:
            logger.warning("gm (掘金量化) 不可用，请安装: pip install gm")

    def _connect(self):
        """连接掘金量化（使用 token 认证）"""
        if not _MYQUANT_AVAILABLE:
            return

        try:
            gm.set_token(self.token)
            self._connected = True
            logger.info(f"掘金量化交易连接成功 (token={self.token[:8]}...)")
        except Exception as e:
            logger.error(f"掘金量化交易连接失败: {e}")
            self._connected = False

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单（股票）"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': '掘金量化未连接'}

        try:
            gm_order_type = 'market' if order_type.lower() == 'market' else 'limit'
            
            result = gm.order(
                symbol=stock_code,
                volume=order_volume,
                side='buy' if order_type.lower().startswith('buy') else 'sell',
                order_type=gm_order_type,
                price=price if gm_order_type == 'limit' else None
            )
            
            return {
                'order_id': result.get('order_id'),
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }
        except Exception as e:
            logger.error(f"掘金量化下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def order_futures(self, account: str, symbol: str, order_type: str,
                     order_volume: int, price: float = 0) -> Dict:
        """下单（期货）"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {'status': 'failed', 'error': '掘金量化未连接'}

        try:
            gm_order_type = 'market' if order_type.lower() == 'market' else 'limit'
            
            result = gm.futures_order(
                symbol=symbol,
                volume=order_volume,
                side='buy' if order_type.lower().startswith('buy') else 'sell',
                order_type=gm_order_type,
                price=price if gm_order_type == 'limit' else None
            )
            
            return {
                'order_id': result.get('order_id'),
                'status': 'submitted',
                'symbol': symbol,
                'order_volume': order_volume,
                'price': price
            }
        except Exception as e:
            logger.error(f"掘金量化期货下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return False

        try:
            result = gm.cancel_order(order_id=order_id)
            return result.get('status') == 'success'
        except Exception as e:
            logger.error(f"掘金量化撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return pd.DataFrame()

        try:
            positions = gm.get_positions()
            if positions:
                return pd.DataFrame(positions)
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"掘金量化获取持仓失败: {e}")
            return pd.DataFrame()

    def get_account(self) -> Dict:
        """获取账户信息"""
        if not self._connected:
            self._connect()
            if not self._connected:
                return {}

        try:
            return gm.get_account()
        except Exception as e:
            logger.error(f"掘金量化获取账户信息失败: {e}")
            return {}

    def reconnect(self):
        """重新连接"""
        logger.info("掘金量化交易主动重连中...")
        self._connected = False
        self._connect()