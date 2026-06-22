#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/xtquant_executor.py

"""
miniQMT 交易执行器（股票/基金/指数/期权）

功能：
1. 下单
2. 撤单
3. 获取持仓

依赖：
    xtquant>=250516.1.1

认证方式：
    account_id（资金账号）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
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

    def __init__(self, account_id: str = None, password: str = None):
        """
        初始化 miniQMT 执行器

        Args:
            account_id: miniQMT 资金账号
            password: miniQMT 密码
        """
        self.account_id = account_id
        self.password = password
        self._connected = False

        if not self.account_id:
            from src.config.settings import settings
            self.account_id = getattr(settings, 'XT_ACCOUNT_ID', '')
            self.password = getattr(settings, 'XT_PASSWORD', '')

        if not _XTQUANT_AVAILABLE:
            logger.warning("xtquant 不可用，请安装: pip install xtquant")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _XTQUANT_AVAILABLE:
            raise RuntimeError("xtquant 未安装，请执行: pip install xtquant")

        try:
            xt_trader.connect(self.account_id, password=self.password)
            self._connected = True
            logger.info(f"miniQMT 交易连接成功 (account={self.account_id})")
        except Exception as e:
            self._connected = False
            logger.error(f"miniQMT 交易连接失败: {e}")
            raise RuntimeError(f"miniQMT 连接失败: {e}")

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        self._ensure_connected()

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
        self._ensure_connected()

        try:
            return xt_trader.cancel_order(order_id)
        except Exception as e:
            logger.error(f"miniQMT 撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        self._ensure_connected()

        try:
            return xt_trader.query_stock_positions(self.account_id)
        except Exception as e:
            logger.error(f"miniQMT 获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("miniQMT 主动重连中...")
        self._connected = False
        self._ensure_connected()