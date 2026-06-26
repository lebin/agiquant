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
import re
from datetime import datetime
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

    # 全市场行情缓存（避免重复调用 stock_zh_a_spot）
    _spot_cache: Optional[pd.DataFrame] = None
    _spot_cache_time: float = 0
    _CACHE_TTL: float = 30.0  # 缓存30秒

    def __init__(self):
        """初始化 AKShare 数据源"""
        self._connected = False

        if not _AKSHARE_AVAILABLE:
            logger.warning("akshare 不可用，请安装: pip install akshare")

    @classmethod
    def _get_cached_spot(cls) -> Optional[pd.DataFrame]:
        """获取缓存的全市场行情（带TTL过期）"""
        import time
        if cls._spot_cache is not None and (time.time() - cls._spot_cache_time) < cls._CACHE_TTL:
            return cls._spot_cache
        return None

    @classmethod
    def _set_cached_spot(cls, df: pd.DataFrame):
        """设置全市场行情缓存"""
        import time
        cls._spot_cache = df
        cls._spot_cache_time = time.time()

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

    @staticmethod
    def _normalize_exchange(exchange: str) -> str:
        """标准化交易所代码（SZSE→SZ, SSE→SH 等）"""
        mapping = {
            'SZSE': 'SZ', 'SSE': 'SH', 'BSE': 'BJ',
            'SHFE': 'SHFE', 'DCE': 'DCE', 'CZCE': 'CZCE',
            'CFFEX': 'CFFEX', 'INE': 'INE', 'GFEX': 'GFEX',
        }
        return mapping.get(exchange.upper(), exchange.upper())

    @staticmethod
    def _parse_symbol(symbol: str):
        """
        解析品种代码，返回 (code, exchange)。

        自动展开期货合约缩写：
        - jm09 → jm2609（2位月份缩写展开为4位年月）
        - jm2609 → jm2609（不变）

        自动去除 agiquant 内部前缀：
        - zs_000001 → 000001（指数代码的 zs_ 前缀，用于避免与股票代码冲突）
        """
        if '.' in symbol:
            code, exchange = symbol.split('.')
            exchange = AKShareDataSource._normalize_exchange(exchange)
        else:
            code = symbol
            exchange = 'SH'

        # 去除 agiquant 内部添加的 zs_ 前缀（指数代码用，不同数据源不需要）
        code = AKShareDataSource.strip_internal_prefix(code)

        # 期货合约缩写展开：jm09 → jm2609
        code = AKShareDataSource._expand_contract_code(code)

        return code, exchange

    @staticmethod
    def _expand_contract_code(code: str) -> str:
        """
        展开期货合约缩写月份为完整年月，统一输出小写。

        jm09 → jm2609（当前年份）
        JM09 → jm2609
        jm2609 → jm2609（已完整，不变）
        AAPL → AAPL（非期货合约，不变）
        """
        match = re.match(r'^([a-zA-Z]+)(\d{2})$', code)
        if match:
            prod = match.group(1).lower()
            month = match.group(2)
            year_suffix = str(datetime.now().year)[2:]  # "26"
            return f"{prod}{year_suffix}{month}"
        return code.lower() if code.isalpha() else code

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """获取历史数据"""
        self._ensure_connected()

        try:
            code, exchange = self._parse_symbol(symbol)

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
        import time as _time
        max_retries = 1
        
        for attempt in range(max_retries + 1):
            try:
                # 股票 + 基金(ETF) 数据（基金ETF与股票共用同一套接口）
                if exchange in ['SH', 'SZ', 'BJ']:
                    prefix = 'sz' if exchange == 'SZ' else ('sh' if exchange == 'SH' else 'bj')
                    full_code = f"{prefix}{code}"
                    
                    if frequency in ('1d', '1w', '1M'):
                        # 优先尝试 stock_zh_a_hist (东方财富)
                        period_map = {'1d': 'daily', '1w': 'weekly', '1M': 'monthly'}
                        stock_df = pd.DataFrame()
                        try:
                            stock_df = ak.stock_zh_a_hist(
                                symbol=code, period=period_map.get(frequency, 'daily'),
                                start_date=start_time, end_date=end_time
                            )
                            if not stock_df.empty:
                                return stock_df
                        except Exception:
                            pass
                        
                        # 回退到 stock_zh_a_daily (新浪，更稳定)
                        try:
                            df = ak.stock_zh_a_daily(symbol=full_code, adjust='')
                            if not df.empty:
                                # 按日期范围过滤
                                if 'date' in df.columns:
                                    df['date'] = pd.to_datetime(df['date'])
                                    if start_time:
                                        df = df[df['date'] >= pd.to_datetime(start_time)]
                                    if end_time:
                                        df = df[df['date'] <= pd.to_datetime(end_time)]
                                return df
                        except Exception:
                            pass

                        # 基金ETF回退：fund_etf_hist_sina（如 159919 沪深300ETF）
                        if exchange in ['SH', 'SZ']:
                            try:
                                df = ak.fund_etf_hist_sina(symbol=full_code)
                                if not df.empty:
                                    if 'date' in df.columns:
                                        df['date'] = pd.to_datetime(df['date'])
                                        if start_time:
                                            df = df[df['date'] >= pd.to_datetime(start_time)]
                                        if end_time:
                                            df = df[df['date'] <= pd.to_datetime(end_time)]
                                    return df
                            except Exception:
                                pass
                    else:
                        # 分钟线
                        try:
                            df = ak.stock_zh_a_minute(symbol=f"{code}.{exchange}", period=frequency)
                            return df
                        except Exception:
                            pass
                    
                    return pd.DataFrame()

                # 指数数据 - 使用 index_zh_a_hist
                elif exchange == 'INDEX':
                    if frequency in ('1d', '1w', '1M'):
                        period_map = {'1d': 'daily', '1w': 'weekly', '1M': 'monthly'}
                        try:
                            df = ak.index_zh_a_hist(
                                symbol=code, period=period_map.get(frequency, 'daily'),
                                start_date=start_time, end_date=end_time
                            )
                            if not df.empty:
                                return df
                        except Exception:
                            pass
                        # 回退：尝试 stock_zh_index_daily
                        try:
                            # akshare 指数代码需要 sh/sz 前缀，如 sh000001
                            index_full = f"sh{code}" if code.startswith('000') or code.startswith('60') else f"sz{code}"
                            df = ak.stock_zh_index_daily(symbol=index_full)
                            if not df.empty:
                                if 'date' in df.columns:
                                    df['date'] = pd.to_datetime(df['date'])
                                    if start_time:
                                        df = df[df['date'] >= pd.to_datetime(start_time)]
                                    if end_time:
                                        df = df[df['date'] <= pd.to_datetime(end_time)]
                                return df
                        except Exception:
                            pass
                    return pd.DataFrame()

                # 期货数据 - 使用 akshare 新版本 API
                elif exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
                    try:
                        # futures_zh_daily_sina 获取期货日线数据
                        symbol_code = f"{code}{exchange.lower()}" if not code.endswith(exchange.lower()) else code
                        df = ak.futures_zh_daily_sina(symbol=symbol_code)
                        if not df.empty:
                            return df
                    except Exception:
                        pass
                    # 回退到 futures_main_sina
                    try:
                        df = ak.futures_main_sina(symbol=code)
                        if not df.empty:
                            return df
                    except Exception:
                        pass
                    # 最后尝试 futures_hist_em
                    try:
                        df = ak.futures_hist_em(symbol=code)
                        return df
                    except Exception:
                        pass
                    return pd.DataFrame()

                df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_time, end_date=end_time)
                return df

            except Exception as e:
                if attempt < max_retries:
                    wait = (attempt + 1) * 2
                    logger.warning(f"AKShare 获取历史数据失败 (尝试 {attempt+1}/{max_retries+1}): {e}，{wait}秒后重试...")
                    _time.sleep(wait)
                else:
                    logger.error(f"AKShare 获取历史数据失败（已达最大重试次数）: {e}")
                    return pd.DataFrame()

    def _fetch_realtime(self, symbol: str) -> Dict:
        """获取单个品种的实时行情"""
        try:
            code, exchange = self._parse_symbol(symbol)

            # 股票实时行情 - 使用缓存的全市场数据
            if exchange in ['SH', 'SZ', 'BJ']:
                df = self._get_cached_spot()
                if df is None:
                    try:
                        df = ak.stock_zh_a_spot()
                        self._set_cached_spot(df)
                    except Exception as e:
                        logger.warning(f"AKShare 获取全市场行情失败: {e}")
                        return None

                # akshare 新版返回的代码格式可能是 'sz000001'（带交易所前缀）
                tick = df[df['代码'] == code]
                if tick.empty:
                    # 尝试带交易所前缀匹配
                    prefix_map = {'SH': 'sh', 'SZ': 'sz', 'BJ': 'bj'}
                    prefix = prefix_map.get(exchange, '')
                    prefixed_code = f"{prefix}{code}"
                    tick = df[df['代码'] == prefixed_code]
                if tick.empty:
                    # 模糊匹配
                    tick = df[df['代码'].str.contains(code, na=False)]
                if tick.empty:
                    return None
                tick = tick.iloc[0].to_dict()
                return {
                    'symbol': symbol,
                    'last_price': float(tick.get('最新价', 0)),
                    'open': float(tick.get('今开', 0)),
                    'high': float(tick.get('最高', 0)),
                    'low': float(tick.get('最低', 0)),
                    'volume': int(tick.get('成交量', 0)),
                    'amount': float(tick.get('成交额', 0)),
                    'change_pct': float(tick.get('涨跌幅', 0)),
                    'change': float(tick.get('涨跌额', 0)),
                    'bid_price': float(tick.get('买入', 0)),
                    'ask_price': float(tick.get('卖出', 0)),
                    'prev_close': float(tick.get('昨收', 0)),
                    'timestamp': pd.Timestamp.now().isoformat()
                }

            # 指数实时行情
            elif exchange == 'INDEX':
                try:
                    # 尝试 stock_zh_index_spot 获取指数实时行情
                    df = ak.stock_zh_index_spot()
                    if df is not None and not df.empty:
                        tick = df[df['代码'] == code]
                        if tick.empty:
                            tick = df[df['名称'] == code]
                        if tick.empty:
                            tick = df[df['代码'].str.contains(code, na=False)]
                        if not tick.empty:
                            tick = tick.iloc[0].to_dict()
                            return {
                                'symbol': symbol,
                                'last_price': float(tick.get('最新价', 0)),
                                'open': float(tick.get('今开', 0)),
                                'high': float(tick.get('最高', 0)),
                                'low': float(tick.get('最低', 0)),
                                'volume': int(float(tick.get('成交量', 0))),
                                'amount': float(tick.get('成交额', 0)),
                                'change_pct': float(tick.get('涨跌幅', 0)),
                                'change': float(tick.get('涨跌额', 0)),
                                'prev_close': float(tick.get('昨收', 0)),
                                'timestamp': pd.Timestamp.now().isoformat()
                            }
                except Exception as e:
                    logger.debug(f"AKShare 获取指数实时行情失败 {code}: {e}")

                # 回退：用全市场股票行情查找指数成分
                try:
                    df = self._get_cached_spot()
                    if df is None:
                        df = ak.stock_zh_a_spot()
                        self._set_cached_spot(df)
                    tick = df[df['代码'] == code]
                    if not tick.empty:
                        tick = tick.iloc[0].to_dict()
                        return {
                            'symbol': symbol,
                            'last_price': float(tick.get('最新价', 0)),
                            'open': float(tick.get('今开', 0)),
                            'high': float(tick.get('最高', 0)),
                            'low': float(tick.get('最低', 0)),
                            'volume': int(tick.get('成交量', 0)),
                            'amount': float(tick.get('成交额', 0)),
                            'change_pct': float(tick.get('涨跌幅', 0)),
                            'change': float(tick.get('涨跌额', 0)),
                            'prev_close': float(tick.get('昨收', 0)),
                            'timestamp': pd.Timestamp.now().isoformat()
                        }
                except Exception:
                    pass
                return None

            # 期货实时行情 - 使用 futures_zh_realtime
            elif exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
                try:
                    df = ak.futures_zh_realtime(symbol=code)
                    if not df.empty:
                        row = df.iloc[0].to_dict()
                        return {
                            'symbol': symbol,
                            'last_price': float(row.get('最新价', 0)),
                            'open': float(row.get('今开盘', 0)),
                            'high': float(row.get('最高价', 0)),
                            'low': float(row.get('最低价', 0)),
                            'volume': int(row.get('成交量', 0)),
                            'open_interest': int(row.get('持仓量', 0)),
                            'bid_price': float(row.get('买一价', 0)),
                            'ask_price': float(row.get('卖一价', 0)),
                            'prev_close': float(row.get('昨结算', 0)),
                            'change_pct': float(row.get('涨跌幅', 0)),
                            'timestamp': pd.Timestamp.now().isoformat()
                        }
                except Exception:
                    pass

                # 回退到 futures_main_sina 日线
                try:
                    df = ak.futures_main_sina(symbol=code)
                    if not df.empty:
                        last = df.iloc[-1]
                        return {
                            'symbol': symbol,
                            'last_price': float(last.get('close', 0)),
                            'open': float(last.get('open', 0)),
                            'high': float(last.get('high', 0)),
                            'low': float(last.get('low', 0)),
                            'volume': int(last.get('volume', 0)),
                            'timestamp': str(last.get('datetime', '')),
                        }
                except Exception:
                    pass

            return None

        except Exception as e:
            logger.debug(f"AKShare 获取实时行情异常 {symbol}: {e}")
            return None

    def _normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化数据格式"""
        if df.empty:
            return df

        column_mapping = {
            '日期': 'datetime', '时间': 'datetime', '交易日期': 'datetime',
            'date': 'datetime',
            'open': 'open', '开盘': 'open', '开盘价': 'open', '今开盘': 'open',
            'high': 'high', '最高': 'high', '最高价': 'high',
            'low': 'low', '最低': 'low', '最低价': 'low',
            'close': 'close', '收盘': 'close', '收盘价': 'close', '最新价': 'close',
            'volume': 'volume', '成交量': 'volume', 'vol': 'volume',
            'amount': 'amount', '成交额': 'amount',
            'change': 'change', '涨跌幅': 'change',
            '持仓量': 'open_interest',
        }

        # 重命名列
        df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})

        # 确保 datetime 列正确
        if 'datetime' in df.columns:
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)

        return df