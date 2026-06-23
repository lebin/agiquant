#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/akshare_adapter.py

"""
AKShare 数据源适配器

功能：
1. 获取历史 K 线数据（股票/期货/基金）
2. 获取实时行情数据
3. 健康检查与重连

依赖：
    akshare>=1.18.64

认证方式：
    无需认证，部分接口需要新浪财经cookie

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import pandas as pd
from typing import Dict, List, Optional
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger

# ==================== 安全导入 akshare ====================
try:
    import akshare as ak
    _AKSHARE_AVAILABLE = True
except ImportError:
    ak = None
    _AKSHARE_AVAILABLE = False
    logger.debug("akshare 不可用，请安装: pip install akshare")


class AKShareDataSource(BaseDataSource):
    """AKShare 数据源适配器"""

    def __init__(self):
        """初始化 AKShare 数据源"""
        self._connected = False

        if not _AKSHARE_AVAILABLE:
            logger.warning("akshare 不可用，请安装: pip install akshare")

    def _ensure_connected(self):
        """确保已连接（懒加载）"""
        if self._connected:
            return

        if not _AKSHARE_AVAILABLE:
            raise RuntimeError("akshare 未安装，请执行: pip install akshare")

        try:
            self._connected = True
            logger.info("AKShare 初始化成功")
        except Exception as e:
            self._connected = False
            logger.error(f"AKShare 初始化失败: {e}")
            raise RuntimeError(f"AKShare 初始化失败: {e}")

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            # 解析品种代码
            if '.' in symbol:
                code, exchange = symbol.split('.')
                exchange = exchange.upper()
            else:
                code = symbol
                exchange = 'SH'

            # 根据交易所选择对应的接口
            df = self._fetch_history(code, exchange, frequency, start_time, end_time)

            if df.empty:
                return pd.DataFrame()

            df = self._normalize_dataframe(df)

            if fields:
                df = df[[f for f in fields if f in df.columns]]

            return df

        except Exception as e:
            logger.error(f"AKShare 获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情数据"""
        self._ensure_connected()

        result = {}
        for symbol in symbols:
            try:
                tick_data = self._fetch_realtime(symbol)
                result[symbol] = tick_data
            except Exception as e:
                logger.error(f"AKShare 获取实时行情失败 {symbol}: {e}")
                result[symbol] = None

        return result

    def check_health(self) -> bool:
        """健康检查"""
        return self._connected

    def reconnect(self):
        """重新连接"""
        logger.info("AKShare 主动重连中...")
        self._connected = False
        self._ensure_connected()

    def _fetch_history(self, code: str, exchange: str, frequency: str,
                      start_time: Optional[str], end_time: Optional[str]) -> pd.DataFrame:
        """根据交易所获取历史数据"""
        try:
            # 股票数据
            if exchange in ['SH', 'SZ', 'BJ']:
                if frequency == '1d':
                    df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_time, end_date=end_time)
                elif frequency == '1w':
                    df = ak.stock_zh_a_hist(symbol=code, period="weekly", start_date=start_time, end_date=end_time)
                elif frequency == '1M':
                    df = ak.stock_zh_a_hist(symbol=code, period="monthly", start_date=start_time, end_date=end_time)
                else:
                    # 分钟线
                    df = ak.stock_zh_a_minute(symbol=f"{code}.{exchange}", period=frequency)
                return df

            # 期货数据
            elif exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
                try:
                    # 尝试使用新浪接口
                    df = ak.futures_sina(symbol=f"{exchange.lower()}_{code.lower()}")
                    if not df.empty:
                        return df
                except:
                    pass

                # 备用：获取连续合约数据
                df = ak.futures_main_sina(symbol=code)
                return df

            # 默认尝试股票接口
            df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_time, end_date=end_time)
            return df

        except Exception as e:
            logger.debug(f"AKShare 获取历史数据异常: {e}")
            return pd.DataFrame()

    def _fetch_realtime(self, symbol: str) -> Dict:
        """获取单个品种的实时行情"""
        try:
            if '.' in symbol:
                code, exchange = symbol.split('.')
                exchange = exchange.upper()
            else:
                code = symbol
                exchange = 'SH'

            # 股票实时行情
            if exchange in ['SH', 'SZ', 'BJ']:
                df = ak.stock_zh_a_spot()
                tick = df[df['代码'] == code].iloc[0].to_dict()
                return {
                    'symbol': symbol,
                    'last_price': float(tick.get('最新价', 0)),
                    'open': float(tick.get('开盘价', 0)),
                    'high': float(tick.get('最高价', 0)),
                    'low': float(tick.get('最低价', 0)),
                    'volume': int(tick.get('成交量', 0)),
                    'amount': float(tick.get('成交额', 0)),
                    'change': float(tick.get('涨跌幅', 0)),
                    'bid_price': float(tick.get('买一价', 0)),
                    'bid_volume': int(tick.get('买一手', 0)),
                    'ask_price': float(tick.get('卖一价', 0)),
                    'ask_volume': int(tick.get('卖一手', 0)),
                    'timestamp': pd.Timestamp.now().isoformat()
                }

            # 期货实时行情
            elif exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
                df = ak.futures_sina(symbol=f"{exchange.lower()}_{code.lower()}")
                if not df.empty:
                    return {
                        'symbol': symbol,
                        'last_price': float(df.iloc[-1]['close']),
                        'open': float(df.iloc[-1]['open']),
                        'high': float(df.iloc[-1]['high']),
                        'low': float(df.iloc[-1]['low']),
                        'volume': int(df.iloc[-1]['volume']),
                        'timestamp': df.iloc[-1]['datetime']
                    }

            return None

        except Exception as e:
            logger.debug(f"AKShare 获取实时行情异常 {symbol}: {e}")
            return None

    def _normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化数据格式"""
        if df.empty:
            return df

        # 常见字段映射
        column_mapping = {
            '日期': 'datetime',
            '时间': 'datetime',
            '交易日期': 'datetime',
            'open': 'open',
            '开盘': 'open',
            '开盘价': 'open',
            'high': 'high',
            '最高': 'high',
            '最高价': 'high',
            'low': 'low',
            '最低': 'low',
            '最低价': 'low',
            'close': 'close',
            '收盘': 'close',
            '收盘价': 'close',
            '最新价': 'close',
            'volume': 'volume',
            '成交量': 'volume',
            'vol': 'volume',
            'amount': 'amount',
            '成交额': 'amount',
            'change': 'change',
            '涨跌幅': 'change',
            'pct_change': 'change'
        }

        # 重命名列
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})

        # 确保 datetime 列正确
        if 'datetime' in df.columns:
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)

        return df