#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/ib_executor.py

"""
盈透证券交易执行器

功能：
1. 下单
2. 撤单
3. 获取持仓

依赖：
    ib_insync>=0.9.86

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

from typing import Dict, Optional
import pandas as pd
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger

# ==================== 安全导入 ib_insync ====================
try:
    import ib_insync as ib
    _IB_AVAILABLE = True
except ImportError:
    ib = None
    _IB_AVAILABLE = False
    logger.debug("ib_insync 不可用，请安装: pip install ib_insync")


class IBExecutor(BaseExecutor):
    """盈透证券交易执行器"""

    def __init__(self, host: str = '127.0.0.1', port: int = 7497, client_id: int = 1,
                 account: str = None):
        """
        初始化盈透执行器

        Args:
            host: IB TWS/Gateway 地址
            port: IB TWS/Gateway 端口
            client_id: 客户端ID
            account: 账户ID
        """
        self.host = host
        self.port = port
        self.client_id = client_id
        self.account = account
        self._ib = None
        self._connected = False

        if not _IB_AVAILABLE:
            logger.warning("ib_insync 不可用，请安装: pip install ib_insync")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _IB_AVAILABLE:
            raise RuntimeError("ib_insync 未安装，请执行: pip install ib_insync")

        try:
            self._ib = ib.IB()
            self._ib.connect(self.host, self.port, clientId=self.client_id)
            if self.account is None:
                self.account = self._ib.whatIfOrder().account
            self._connected = True
            logger.info(f"盈透交易连接成功 (account={self.account})")
        except Exception as e:
            self._connected = False
            logger.error(f"盈透交易连接失败: {e}")
            raise RuntimeError(f"盈透连接失败: {e}")

    def _get_contract(self, symbol: str):
        """获取合约对象"""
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
        self._ensure_connected()

        try:
            contract = self._get_contract(stock_code)
            order = ib.Order()
            order.action = 'BUY'
            order.totalQuantity = order_volume
            order.orderType = 'LMT' if order_type == 'limit' else 'MKT'
            if order_type == 'limit':
                order.lmtPrice = price
            order.account = account or self.account

            trade = self._ib.placeOrder(contract, order)

            return {
                'order_id': str(trade.order.orderId),
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }

        except Exception as e:
            logger.error(f"盈透下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        self._ensure_connected()

        try:
            self._ib.cancelOrder(int(order_id))
            return True
        except Exception as e:
            logger.error(f"盈透撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        self._ensure_connected()

        try:
            positions = self._ib.positions()
            return pd.DataFrame([{
                'symbol': pos.contract.symbol,
                'quantity': pos.position,
                'avg_price': pos.avgCost,
                'market_price': pos.marketPrice,
                'unrealized_pnl': pos.unrealizedPNL
            } for pos in positions])
        except Exception as e:
            logger.error(f"盈透获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("盈透主动重连中...")
        self._connected = False
        if self._ib:
            try:
                self._ib.disconnect()
            except Exception:
                pass
        self._ensure_connected()