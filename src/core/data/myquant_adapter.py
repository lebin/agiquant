#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/myquant_adapter.py

"""
MyQuantSource - 掘金量化数据源适配器（gm）

★ 使用 token 认证（不是 username+password）
★ 文件名保持 myquant_adapter.py 不变

功能：
1. 获取历史 K 线数据
2. 获取实时行情
3. 健康检查与重连

依赖：
    gm>=3.0.184  # 掘金量化 SDK

认证方式：
    token（从 .env 的 GM_TOKEN 读取）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
- 认证失败时自动回退到内置数据源
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger
from src.config.settings import settings

# ==================== 安全导入 gm ====================
try:
    import gm
    _GM_AVAILABLE = True
except ImportError:
    gm = None
    _GM_AVAILABLE = False
    logger.debug("gm 不可用，请安装: pip install gm")


class MyQuantDataSource(BaseDataSource):
    """
    MyQuantSource - 掘金量化数据源适配器

    使用 token 认证（掘金量化 gm SDK）
    """

    def __init__(self):
        """
        初始化掘金量化数据源

        注意：此处不做任何认证操作，认证在 _ensure_connected() 中延迟执行
        """
        self.token = settings.GM_TOKEN
        self._connected = False
        self._login_success = False

        if not _GM_AVAILABLE:
            logger.warning("gm 不可用，请安装: pip install gm")
            return

        if not self.token:
            logger.warning("GM_TOKEN 未设置，请在 .env 中配置")

    def _ensure_connected(self):
        """
        确保已连接（懒加载认证）

        首次调用时执行 token 认证，后续调用直接返回。
        认证失败时记录错误并抛出异常。
        """
        if self._connected and self._login_success:
            return

        if not _GM_AVAILABLE:
            raise RuntimeError("gm 未安装，请执行: pip install gm")

        if not self.token:
            raise ValueError("GM_TOKEN 未设置，请在 .env 中配置")

        try:
            # ★ 使用 token 认证（掘金量化官方方式）
            gm.login(token=self.token)
            self._login_success = True
            self._connected = True
            logger.info("掘金量化 (MyQuant) 连接成功 (token 认证)")
        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"掘金量化 token 认证失败: {e}")
            raise RuntimeError(f"掘金量化认证失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        获取历史 K 线数据

        Args:
            symbol: 品种代码
            frequency: K线周期（'1d', '1h', '1m'）
            start_time: 开始时间
            end_time: 结束时间
            fields: 需要返回的字段列表

        Returns:
            pandas.DataFrame: 历史K线数据
        """
        self._ensure_connected()

        try:
            # 掘金量化获取历史数据
            df = gm.get_history(
                symbol=symbol,
                frequency=frequency,
                start_time=start_time,
                end_time=end_time
            )

            if df.empty:
                return df

            # 标准化列名
            df.rename(columns={
                'datetime': 'datetime',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            }, inplace=True)

            if 'datetime' in df.columns:
                df['datetime'] = pd.to_datetime(df['datetime'])
                df.set_index('datetime', inplace=True)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.error(f"掘金量化获取历史数据失败 {symbol}: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """
        获取实时行情

        Args:
            symbols: 品种代码列表

        Returns:
            Dict: {symbol: { 'last_price': float, 'bid_price': float, ... }}
        """
        self._ensure_connected()

        try:
            tick_data = gm.get_quote(symbols)
            result = {}

            for symbol in symbols:
                if symbol in tick_data:
                    data = tick_data[symbol]
                    result[symbol] = {
                        'symbol': symbol,
                        'last_price': data.get('last_price', 0),
                        'bid_price': data.get('bid_price', 0),
                        'ask_price': data.get('ask_price', 0),
                        'volume': data.get('volume', 0),
                        'high': data.get('high', 0),
                        'low': data.get('low', 0),
                        'open': data.get('open', 0),
                        'close': data.get('close', 0),
                        'timestamp': data.get('time', ''),
                        'error': False
                    }
                else:
                    result[symbol] = None

            return result

        except Exception as e:
            logger.error(f"掘金量化获取实时行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        if not _GM_AVAILABLE:
            return False

        if not self._connected or not self._login_success:
            return False

        try:
            # 简单的健康检查：尝试获取一个测试行情
            gm.get_quote(['000001.SZ'])
            return True
        except Exception:
            return False

    def reconnect(self):
        """重新连接"""
        logger.info("掘金量化主动重连中...")
        self._connected = False
        self._login_success = False

        if _GM_AVAILABLE:
            try:
                gm.logout()
            except Exception:
                pass

        self._ensure_connected()