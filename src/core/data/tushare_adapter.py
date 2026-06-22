#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tushare_adapter.py

"""
Tushare 数据源适配器

功能：
1. 获取历史 K 线数据（股票/期货）
2. 健康检查与重连

依赖：
    tushare>=1.4.0

认证方式：
    token

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 tushare ====================
try:
    import tushare as ts
    _TUSHARE_AVAILABLE = True
except ImportError:
    ts = None
    _TUSHARE_AVAILABLE = False
    logger.debug("tushare 不可用，请安装: pip install tushare")


class TushareDataSource(BaseDataSource):
    """Tushare 数据源适配器"""

    def __init__(self, token: str = None):
        """
        初始化 Tushare 数据源

        Args:
            token: Tushare Token
        """
        self.token = token
        self.pro = None
        self._connected = False

        if not self.token:
            from src.config.settings import settings
            self.token = getattr(settings, 'TUSHARE_TOKEN', '')

        if not _TUSHARE_AVAILABLE:
            logger.warning("tushare 不可用，请安装: pip install tushare")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _TUSHARE_AVAILABLE:
            raise RuntimeError("tushare 未安装，请执行: pip install tushare")

        if not self.token:
            raise ValueError("TUSHARE_TOKEN 未设置，请在 .env 中配置")

        try:
            self.pro = ts.pro_api(self.token)
            self._connected = True
            logger.info(f"Tushare 连接成功 (token={self.token[:8]}...)")
        except Exception as e:
            self._connected = False
            logger.error(f"Tushare 连接失败: {e}")
            raise RuntimeError(f"Tushare 认证失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            if '.' in symbol:
                code, exchange = symbol.split('.')
                ts_code = f"{code}.{exchange}"
            else:
                ts_code = symbol

            # 判断品种类型
            if self._is_stock(symbol):
                df = self.pro.daily(ts_code=ts_code, start_date=start_time, end_date=end_time)
            elif self._is_futures(symbol):
                df = self.pro.futures_daily(ts_code=ts_code, start_date=start_time, end_date=end_time)
            else:
                return pd.DataFrame()

            if df.empty:
                return pd.DataFrame()

            df.rename(columns={
                'trade_date': 'datetime',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'vol': 'volume'
            }, inplace=True)

            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.error(f"Tushare 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """Tushare 实时行情需要 Pro 版"""
        logger.warning("Tushare 实时行情需要 Pro 版")
        return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("Tushare 主动重连中...")
        self._connected = False
        self._ensure_connected()

    def _is_stock(self, symbol: str) -> bool:
        return '.' in symbol and symbol.split('.')[1].upper() in ['SH', 'SZ', 'BJ']

    def _is_futures(self, symbol: str) -> bool:
        return '.' in symbol and symbol.split('.')[1].upper() in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']