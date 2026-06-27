#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tqsdk_adapter.py

"""
TqSdk 数据源适配器（期货）

功能：
1. 获取历史 K 线数据（期货）
2. 获取实时行情（期货）
3. 健康检查与重连

依赖：
    tqsdk>=3.10.1

认证方式：
    username + password（支持模拟盘和实盘）

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.symbol_manager import SymbolManager
from src.core.utils.logger import logger

# ==================== 安全导入 TqSdk ====================
try:
    from tqsdk import TqApi, TqAuth, TqSim, TqAccount
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = None
    TqAuth = None
    TqSim = None
    TqAccount = None
    _TQSDK_AVAILABLE = False
    logger.debug("TqSdk 不可用，请安装: pip install tqsdk")


class TqSdkDataSource(BaseDataSource):
    """TqSdk 数据源适配器（期货）"""

    def __init__(self, username: str = None, password: str = None,
                 account_id: Optional[str] = None, sim_mode: bool = True):
        """
        初始化 TqSdk 数据源

        Args:
            username: 天勤账号
            password: 天勤密码
            account_id: 实盘账户ID（实盘模式需要）
            sim_mode: True=模拟盘, False=实盘
        """
        self.username = username
        self.password = password
        self.account_id = account_id
        self.sim_mode = sim_mode
        self.symbol_manager = SymbolManager()
        self._api = None
        self._connected = False

        if not self.username or not self.password:
            from src.config.settings import settings
            self.username = getattr(settings, 'TQ_USERNAME', '')
            self.password = getattr(settings, 'TQ_PASSWORD', '')
            self.sim_mode = getattr(settings, 'TQ_SIM_MODE', True)

        if not _TQSDK_AVAILABLE:
            logger.warning("TqSdk 不可用，请安装: pip install tqsdk")

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected:
            return

        if not _TQSDK_AVAILABLE:
            raise RuntimeError("TqSdk 未安装，请执行: pip install tqsdk")

        if not self.username or not self.password:
            raise ValueError("TqSdk 用户名或密码未设置")

        try:
            auth = TqAuth(self.username, self.password)

            if self.sim_mode:
                self._api = TqApi(TqSim(), auth=auth)
            else:
                if not self.account_id:
                    raise ValueError("实盘模式必须提供 account_id")
                self._api = TqApi(TqAccount(self.account_id), auth=auth)

            self._connected = True
            logger.info(f"TqSdk 连接成功 (sim_mode={self.sim_mode})")
        except Exception as e:
            self._connected = False
            logger.error(f"TqSdk 连接失败: {e}")
            raise RuntimeError(f"TqSdk 认证失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            # 如果已经是 TQSdk 格式（如 KQ.m@SHFE.rb），直接使用
            if symbol.startswith("KQ."):
                tqsdk_symbol = symbol
            else:
                tqsdk_symbol = self.symbol_manager.to_tqsdk(symbol)

            freq_map = {'1d': 86400, '1h': 3600, '1m': 60, 'tick': 0}
            duration = freq_map.get(frequency, 86400)

            import time
            if duration > 0:
                # TQSdk v3 API: get_kline_serial 获取K线序列
                # 返回 TqDataFrame (pandas DataFrame 子类)
                klines = self._api.get_kline_serial(
                    tqsdk_symbol,
                    duration_seconds=duration,
                    data_length=200
                )
                # 等待K线数据就绪
                self._api.wait_update(deadline=time.time() + 5)
                # TqDataFrame 是 DataFrame 子类，直接转标准 DataFrame
                df = pd.DataFrame(klines) if klines is not None else pd.DataFrame()
            else:
                # tick 数据
                ticks = self._api.get_tick_serial(tqsdk_symbol, data_length=200)
                self._api.wait_update(deadline=time.time() + 5)
                df = pd.DataFrame(ticks) if ticks is not None else pd.DataFrame()

            if df.empty:
                logger.warning(f"TqSdk 未获取到数据: {symbol}，回退到模拟数据")
                return self._fallback_to_simulated(symbol, frequency, start_time, end_time, fields)

            # TQSdk 返回的列名映射
            col_mapping = {
                'open_oi': 'open_interest',
                'close_oi': 'close_interest',
            }
            df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns}, inplace=True)

            # 确保 datetime 索引
            if 'datetime' in df.columns:
                df['datetime'] = pd.to_datetime(df['datetime'])
                df.set_index('datetime', inplace=True)
            else:
                df.index = pd.to_datetime(df.index)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.warning(f"TqSdk 获取历史数据失败: {e}，回退到模拟数据")
            return self._fallback_to_simulated(symbol, frequency, start_time, end_time, fields)

    def _fallback_to_simulated(self, symbol: str, frequency: str,
                              start_time: Optional[str], end_time: Optional[str],
                              fields: Optional[List[str]]) -> pd.DataFrame:
        """回退到模拟数据源"""
        try:
            from src.core.data.simulated_adapter import SimulatedDataSource
            simulated = SimulatedDataSource()
            return simulated.get_history(symbol, frequency, start_time, end_time, fields)
        except Exception as e:
            logger.error(f"模拟数据源也失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情"""
        self._ensure_connected()

        try:
            # 批量订阅行情
            tqsdk_symbols = [self.symbol_manager.to_tqsdk(s) for s in symbols]
            quotes = self._api.get_quote_list(tqsdk_symbols)

            # 等待行情数据到达
            import time
            self._api.wait_update(deadline=time.time() + 5)

            result = {}
            for i, symbol in enumerate(symbols):
                tqsdk_symbol = tqsdk_symbols[i]
                quote = quotes.get(tqsdk_symbol)
                if quote is None:
                    result[symbol] = None
                    continue

                # TQSdk Quote 对象属性: bid_price1/ask_price1, highest/lowest
                bid_price = getattr(quote, 'bid_price1', 0) or 0
                ask_price = getattr(quote, 'ask_price1', 0) or 0
                timestamp = getattr(quote, 'datetime', '')
                if hasattr(timestamp, 'isoformat'):
                    timestamp = timestamp.isoformat()
                elif hasattr(timestamp, '__str__'):
                    timestamp = str(timestamp)

                result[symbol] = {
                    'symbol': symbol,
                    'last_price': float(getattr(quote, 'last_price', 0) or 0),
                    'bid_price': float(bid_price),
                    'ask_price': float(ask_price),
                    'volume': int(getattr(quote, 'volume', 0) or 0),
                    'high': float(getattr(quote, 'highest', 0) or 0),
                    'low': float(getattr(quote, 'lowest', 0) or 0),
                    'open': float(getattr(quote, 'open', 0) or 0),
                    'close': float(getattr(quote, 'close', 0) or 0),
                    'prev_close': float(getattr(quote, 'pre_close', 0) or 0),
                    'pre_settlement': float(getattr(quote, 'pre_settlement', 0) or 0),
                    'open_interest': int(getattr(quote, 'open_interest', 0) or 0),
                    'instrument_name': str(getattr(quote, 'instrument_name', '') or ''),
                    'timestamp': timestamp,
                    'error': False
                }

            return result

        except Exception as e:
            logger.error(f"TqSdk 获取行情失败: {e}")
            return {sym: None for sym in symbols}

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("TqSdk 主动重连中...")
        self._connected = False
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
        self._ensure_connected()