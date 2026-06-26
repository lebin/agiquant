#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/base_data_source.py

"""
数据源抽象基类

定义所有数据源适配器必须实现的接口：
1. get_history(): 获取历史K线数据
2. get_full_tick(): 获取实时行情
3. check_health(): 健康检查
4. reconnect(): 重新连接

设计原则：
- 所有数据源适配器必须继承此基类
- 不包含任何第三方依赖
- 子类可以实现 subscribe/unsubscribe 等可选接口
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import pandas as pd


class BaseDataSource(ABC):
    """数据源抽象基类"""

    # ==================== 公共工具方法 ====================

    @staticmethod
    def strip_internal_prefix(code: str) -> str:
        """
        去除 agiquant 内部添加的代码前缀。

        agiquant 为避免代码冲突，对某些品种添加了内部前缀：
        - 指数: zs_000001 → 000001（避免与股票代码 000001 冲突）

        不同数据源使用各自的代码格式（如 000001.sh / 000001 / 000001.SH），
        不认 agiquant 的内部前缀，因此在传给任何数据源前必须去除。

        Args:
            code: agiquant 内部品种代码（可能带 zs_ 前缀）

        Returns:
            去除内部前缀后的纯品种代码
        """
        if code.startswith('zs_'):
            return code[3:]
        return code

    @abstractmethod
    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        获取历史K线数据

        Args:
            symbol: 品种代码（如 'rb2501.SHFE', '000001.SZ'）
            frequency: K线周期（'1d', '1h', '1m', 'tick'）
            start_time: 开始时间（'YYYY-MM-DD' 或 'YYYY-MM-DD HH:MM:SS'）
            end_time: 结束时间
            fields: 需要返回的字段列表（如 ['open', 'high', 'low', 'close']）

        Returns:
            pandas.DataFrame: 历史K线数据，索引为 datetime
        """
        pass

    @abstractmethod
    def get_full_tick(self, symbols: List[str]) -> Dict:
        """
        获取实时行情

        Args:
            symbols: 品种代码列表

        Returns:
            Dict: {symbol: { 'last_price': float, 'bid_price': float, ... }}
        """
        pass

    @abstractmethod
    def check_health(self) -> bool:
        """健康检查"""
        pass

    @abstractmethod
    def reconnect(self):
        """重新连接"""
        pass

    # ==================== 可选接口 ====================

    def subscribe(self, symbol: str, callback):
        """
        订阅实时行情（可选实现）

        Args:
            symbol: 品种代码
            callback: 回调函数，接收行情数据作为参数
        """
        pass

    def unsubscribe(self, symbol: str, callback=None):
        """
        取消订阅（可选实现）

        Args:
            symbol: 品种代码
            callback: 要取消的回调函数，如果为 None 则取消所有
        """
        pass