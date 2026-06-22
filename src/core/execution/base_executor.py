#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/base_executor.py

"""
交易执行器抽象基类

定义所有交易执行器必须实现的接口：
1. order_stock(): 下单
2. cancel_order(): 撤单
3. get_positions(): 获取持仓

设计原则：
- 所有交易执行器必须继承此基类
- 不包含任何第三方依赖
- 子类可以实现 get_account_info() 等可选接口
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional
import pandas as pd


class BaseExecutor(ABC):
    """交易执行器抽象基类"""

    @abstractmethod
    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """
        下单

        Args:
            account: 账户ID
            stock_code: 品种代码
            order_type: 订单类型（'limit' 或 'market'）
            order_volume: 交易数量
            price: 交易价格（市价单可填0）

        Returns:
            订单结果字典，包含 order_id, status, symbol, order_volume, price
        """
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """
        撤单

        Args:
            order_id: 订单ID

        Returns:
            True: 撤单成功
            False: 撤单失败
        """
        pass

    @abstractmethod
    def get_positions(self) -> pd.DataFrame:
        """
        获取持仓

        Returns:
            pandas.DataFrame: 持仓数据
        """
        pass

    # ==================== 可选接口 ====================

    def get_account_info(self) -> Dict:
        """
        获取账户信息（可选实现）

        Returns:
            账户信息字典
        """
        return {}

    def reconnect(self):
        """重新连接（可选实现）"""
        pass

    def check_health(self) -> bool:
        """健康检查（可选实现）"""
        return True