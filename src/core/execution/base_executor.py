#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/base_executor.py

from abc import ABC, abstractmethod
from typing import Dict, Optional
import pandas as pd


class BaseExecutor(ABC):
    """交易执行器抽象基类"""

    @abstractmethod
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单"""
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        pass

    @abstractmethod
    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        pass

    def get_account_info(self) -> Dict:
        """获取账户信息（可选实现）"""
        return {}