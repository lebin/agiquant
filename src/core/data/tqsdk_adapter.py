#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tqsdk_adapter.py

"""
TqSdk 数据源适配器（期货）

功能：
1. 获取历史 K 线数据（期货）—— 每次请求独立创建/关闭 TqApi
2. 获取实时行情（期货）—— 持久连接
3. 健康检查与重连

依赖：
    tqsdk>=3.10.1

认证方式：
    username + password（支持模拟盘和实盘）

设计原则：
- 历史数据：每次请求创建新 TqApi，用完即关（参考 temp/download_futures.py）
- 实时行情：持久连接，懒加载认证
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

# ==================== 频率 → duration_seconds 映射 ====================
# tqsdk get_kline_serial 要求的 duration_seconds 参数
# 参考: skills/tqsdk-trading-and-data/references/market-data.md
_FREQ_DURATION_MAP = {
    'tick': 0,
    '1m':   60,
    '5m':   300,
    '15m':  900,
    '30m':  1800,
    '1h':   3600,
    '2h':   7200,
    '4h':   14400,
    '8h':   28800,
    '12h':  43200,
    '1d':   86400,
}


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
        self.auth = None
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
            # 需要检查访问令牌是否过期，7天后过期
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
                   fields: Optional[List[str]] = None,
                   data_length: int = 3600) -> pd.DataFrame:
        """
        获取历史K线数据（期货）。

        每次请求独立创建 TqApi，用完即关。
        参考实现: temp/download_futures.py

        Args:
            symbol: 标准化品种代码（如 jm2609.DCE）
            frequency: K线周期（1m/5m/15m/30m/1h/2h/4h/8h/12h/1d/tick）
            start_time: 开始时间（暂未使用，tqsdk 通过 data_length 控制）
            end_time: 结束时间（暂未使用）
            fields: 返回字段列表
            data_length: 获取的K线根数，默认 3600
        """
        if not _TQSDK_AVAILABLE:
            raise RuntimeError("TqSdk 未安装，请执行: pip install tqsdk")

        if not self.username or not self.password:
            raise ValueError("TqSdk 用户名或密码未设置")

        # 频率 → duration_seconds
        duration = _FREQ_DURATION_MAP.get(frequency)
        if duration is None:
            logger.warning(f"TqSdk 不支持的频率: {frequency}")
            return pd.DataFrame()

        # 符号转换：jm2609.DCE → DCE.jm2609（大写交易所.合约代码）
        if symbol.startswith("KQ."):
            tqsdk_symbol = symbol
        elif '.' in symbol:
            code, exchange = symbol.split('.', 1)
            tqsdk_symbol = f"{exchange.upper()}.{code}"
        else:
            tqsdk_symbol = symbol

        api = None
        try:
            # auth = TqAuth(self.username, self.password)
            self._ensure_connected()

            if self.sim_mode:
                api = TqApi(TqSim(), auth=self.auth)
            else:
                if not self.account_id:
                    raise ValueError("实盘模式必须提供 account_id")
                api = TqApi(TqAccount(self.account_id), auth=self.auth)

            if duration > 0:
                # get_kline_serial 返回 TqDataFrame（DataFrame 子类）
                klines = api.get_kline_serial(
                    tqsdk_symbol,
                    duration_seconds=duration,
                    data_length=data_length,
                )
                df = klines.copy()
            else:
                # tick 数据
                ticks = api.get_tick_serial(tqsdk_symbol, data_length=data_length)
                df = ticks.copy()

            if df.empty:
                logger.warning(f"TqSdk 未获取到数据: {symbol} ({frequency})")
                return pd.DataFrame()

            # 过滤掉成交量为 0 的K线（未开市或无效数据）
            if 'volume' in df.columns:
                df = df[df['volume'] > 0]

            if df.empty:
                logger.warning(f"TqSdk {symbol} ({frequency}) 无有效成交量数据")
                return pd.DataFrame()

            # 时间转换：tqsdk 返回 UTC 纳秒时间戳，转为北京时间
            df['datetime'] = pd.to_datetime(df['datetime'], unit='ns')
            if df['datetime'].dt.tz is None:
                df['datetime'] = df['datetime'] + pd.Timedelta(hours=8)

            # 列名映射：统一为标准命名
            col_mapping = {
                'open_oi': 'open_interest',
                'close_oi': 'close_interest',
            }
            df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns}, inplace=True)

            # 设置 datetime 为索引
            df.set_index('datetime', inplace=True)
            df.index.name = 'datetime'

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.warning(f"TqSdk 获取历史数据失败 {symbol} ({frequency}): {e}")
            return pd.DataFrame()
        finally:
            if api:
                try:
                    api.close()
                except Exception:
                    pass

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