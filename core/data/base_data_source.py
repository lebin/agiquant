#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import pandas as pd

class BaseDataSource(ABC):
    """数据源抽象基类"""
    
    @abstractmethod
    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        pass
    
    @abstractmethod
    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        pass
    
    @abstractmethod
    def check_health(self) -> bool:
        """健康检查"""
        pass
    
    @abstractmethod
    def reconnect(self):
        """重新连接"""
        pass