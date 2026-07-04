#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/tqsdk_adapter.py

"""
TqSdk 数据源适配器（期货行情）

功能：
1. 获取历史 K 线数据（期货）—— 复用持久 TqApi 连接
2. 获取实时行情（期货）—— 持久连接
3. 健康检查与重连

依赖：
    tqsdk>=3.10.1

认证方式：
    username + password → TqAuth（访问令牌 7 天后过期，自动重建）
    只使用 TqSim 模拟账户（本适配器仅用于行情数据，不涉及交易）

设计原则：
- 持久 TqApi 连接，历史K线和实时行情复用同一连接
- 懒加载认证，启动时不做任何认证
- TqAuth 令牌 7 天过期，过期后自动重建 TqApi
"""

import pandas as pd
import time
import re
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.symbol_manager import SymbolManager
from src.core.utils.logger import logger

# ==================== 安全导入 TqSdk ====================
try:
    from tqsdk import TqApi, TqAuth, TqSim
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = None
    TqAuth = None
    TqSim = None
    _TQSDK_AVAILABLE = False
    logger.debug("TqSdk 不可用，请安装: pip install tqsdk")

# TqAuth 访问令牌有效期：7 天
_AUTH_EXPIRE_SECONDS = 7 * 24 * 3600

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


def _to_czce_3digit(code: str) -> str:
    """CZCE 合约代码 4位→3位：RM2609 → RM609（去十位年，1位年+2位月）"""
    m = re.match(r'^([A-Za-z]+)(\d+)$', code)
    if not m:
        return code
    prod, digits = m.group(1), m.group(2)
    if len(digits) == 3:
        return code  # 已是3位
    if len(digits) == 4:
        return prod + digits[1:]  # 去十位年
    return code


class TqSdkDataSource(BaseDataSource):
    """TqSdk 数据源适配器（期货行情，仅用 TqSim）"""

    def __init__(self, username: str = None, password: str = None):
        """
        初始化 TqSdk 数据源（仅用于行情数据，始终使用 TqSim）

        Args:
            username: 天勤账号
            password: 天勤密码
        """
        self.username = username
        self.password = password
        self.symbol_manager = SymbolManager()
        self._auth = None
        self._auth_created_at: float = 0  # auth 创建时间戳
        self._api = None
        self._connected = False

        if not self.username or not self.password:
            from src.config.settings import settings
            self.username = getattr(settings, 'TQ_USERNAME', '')
            self.password = getattr(settings, 'TQ_PASSWORD', '')

        if not _TQSDK_AVAILABLE:
            logger.warning("TqSdk 不可用，请安装: pip install tqsdk")

    def _is_auth_expired(self) -> bool:
        """检查 TqAuth 访问令牌是否已过期（7 天）"""
        if self._auth is None:
            return True
        return (time.time() - self._auth_created_at) > _AUTH_EXPIRE_SECONDS

    def _ensure_connected(self):
        """确保已连接（懒加载认证，auth 过期自动重建）"""
        # 已连接且 auth 未过期，直接复用
        if self._connected and not self._is_auth_expired():
            return

        # auth 过期或未连接：先断开旧连接
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
            self._api = None
        self._connected = False

        if not _TQSDK_AVAILABLE:
            raise RuntimeError("TqSdk 未安装，请执行: pip install tqsdk")

        if not self.username or not self.password:
            raise ValueError("TqSdk 用户名或密码未设置")

        try:
            self._auth = TqAuth(self.username, self.password)
            self._auth_created_at = time.time()
            # 行情数据只使用 TqSim，不涉及真实交易账户
            self._api = TqApi(TqSim(), auth=self._auth)
            self._connected = True
            logger.info("TqSdk 行情连接成功 (TqSim, auth 已更新)")
        except Exception as e:
            self._connected = False
            self._auth = None
            self._auth_created_at = 0
            logger.error(f"TqSdk 连接失败: {e}")
            raise RuntimeError(f"TqSdk 认证失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None,
                   data_length: int = 3600) -> pd.DataFrame:
        """
        获取历史K线数据（期货）。

        复用持久 TqApi 连接，不再每次独立创建。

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
        # CZCE 合约代码3位数字：RM2609 → RM609
        if symbol.startswith("KQ."):
            tqsdk_symbol = symbol
        elif '.' in symbol:
            code, exchange = symbol.split('.', 1)
            exchange_upper = exchange.upper()
            if exchange_upper == 'CZCE':
                code = _to_czce_3digit(code)
            tqsdk_symbol = f"{exchange_upper}.{code}"
        else:
            tqsdk_symbol = symbol

        try:
            # 复用持久 TqApi 连接（auth 过期会自动重建）
            self._ensure_connected()

            if duration > 0:
                # get_kline_serial 返回 TqDataFrame（DataFrame 子类）
                klines = self._api.get_kline_serial(
                    tqsdk_symbol,
                    duration_seconds=duration,
                    data_length=data_length,
                )
                df = klines.copy()
            else:
                # tick 数据
                ticks = self._api.get_tick_serial(tqsdk_symbol, data_length=data_length)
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

            # 补充 amount 列（tqsdk 的 get_kline_serial 不返回成交金额）
            if 'amount' not in df.columns and 'volume' in df.columns and 'close' in df.columns:
                from src.core.data.local_data.kline_convert import estimate_kline_amount
                df['amount'] = estimate_kline_amount(df, symbol)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.warning(f"TqSdk 获取历史数据失败 {symbol} ({frequency}): {e}")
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

    def close(self):
        """关闭连接，释放资源（避免 asyncio Task pending 警告）"""
        if self._api is None:
            return
        self._connected = False
        self._auth = None
        self._auth_created_at = 0
        try:
            self._api.close()
            # 给 tqsdk 内部事件循环一点时间处理关闭信号，
            # 避免 _notify_watcher 协程在事件循环销毁时还处于 pending 状态
            time.sleep(0.15)
        except Exception:
            pass
        finally:
            self._api = None
        logger.debug("TqSdk 数据源连接已关闭")

    def __del__(self):
        """析构时确保释放资源（安全网）"""
        try:
            self.close()
        except Exception:
            pass

    def reconnect(self):
        """重新连接（强制重建 auth 和 TqApi）"""
        logger.info("TqSdk 主动重连中...")
        self._connected = False
        self._auth = None
        self._auth_created_at = 0
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
            self._api = None
        self._ensure_connected()