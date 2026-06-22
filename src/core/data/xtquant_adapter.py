#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/xtquant_adapter.py

"""
miniQMT 数据源适配器（股票/基金/指数/期权）

功能：
1. 获取历史 K 线数据
2. 获取实时行情
3. 健康检查与重连

依赖：
    xtquant>=250516.1.1

认证方式：
    account_id（资金账号）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 xtquant ====================
try:
    from xtquant import xtdata
    _XTQUANT_AVAILABLE = True
except ImportError:
    xtdata = None
    _XTQUANT_AVAILABLE = False
    logger.debug("xtquant 不可用，请安装: pip install xtquant")


class XtQuantDataSource(BaseDataSource):
    """miniQMT 数据源适配器"""

    def __init__(self, account_id: str = None):
        """
        初始化 miniQMT 数据源

        Args:
            account_id: miniQMT 资金账号
        """
        self.account_id = account_id
        self._connected = False

        if not self.account_id:
            from src.config.settings import settings
            self.account_id = getattr(settings, 'XT_ACCOUNT_ID', '')

        if not _XTQUANT_AVAILABLE:
            logger.warning("xtquant 不可用，请安装: pip install xtquant")

    def _ensure_connected(self):
        """确保已连接（懒加载初始化）"""
        if self._connected:
            return

        if not _XTQUANT_AVAILABLE:
            raise RuntimeError("xtquant 未安装，请执行: pip install xtquant")

        try:
            xtdata.init()
            xtdata.enable_hello()
            self._connected = True
            logger.info(f"miniQMT 连接成功 (account={self.account_id})")
        except Exception as e:
            self._connected = False
            logger.error(f"miniQMT 连接失败: {e}")
            raise RuntimeError(f"miniQMT 初始化失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            # 转换时间格式
            start = pd.to_datetime(start_time).strftime('%Y%m%d') if start_time else None
            end = pd.to_datetime(end_time).strftime('%Y%m%d') if end_time else None

            period_map = {'1d': '1d', '1h': '1h', '1m': '1m', 'tick': 'tick'}
            period = period_map.get(frequency, '1d')

            data = xtdata.get_market_data_ex(
                stock_list=[symbol],
                period=period,
                start_time=start,
                end_time=end,
                count=-1
            )

            if not data or symbol not in data:
                return pd.DataFrame()

            df = data[symbol]
            df.rename(columns={
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            }, inplace=True)

            df.index = pd.to_datetime(df.index)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.error(f"miniQMT 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        self._ensure_connected()

        try:
            data = xtdata.get_full_tick(symbols)
            result = {}

            for symbol in symbols:
                if symbol in data:
                    q = data[symbol]
                    result[symbol] = {
                        'symbol': symbol,
                        'last_price': q.get('close', 0),
                        'bid_price': q.get('bid1', 0),
                        'ask_price': q.get('ask1', 0),
                        'volume': q.get('volume', 0),
                        'high': q.get('high', 0),
                        'low': q.get('low', 0),
                        'open': q.get('open', 0),
                        'close': q.get('close', 0),
                        'timestamp': q.get('time', ''),
                        'error': False
                    }
                else:
                    result[symbol] = None

            return result

        except Exception as e:
            logger.error(f"miniQMT 获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("miniQMT 主动重连中...")
        self._connected = False
        if _XTQUANT_AVAILABLE:
            try:
                xtdata.close()
            except Exception:
                pass
        self._ensure_connected()