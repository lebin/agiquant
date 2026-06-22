#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/realtime_fetcher.py

"""
实时行情获取器 - 新浪（期货）/ 腾讯（股票）

功能：
1. 从新浪财经获取期货实时行情
2. 从腾讯财经获取股票实时行情
3. 开箱即用，无需 API Key

设计原则：
- 不依赖任何第三方数据源 SDK
- 仅使用 Python 标准库（urllib）
- 免费公开 API，仅供学习和测试使用

注意：
- 新浪和腾讯的公开 API 可能随时变更
- 生产环境建议使用正式数据源
"""

import re
import urllib.request
import urllib.parse
from typing import Dict, Optional
from datetime import datetime
from src.core.utils.logger import logger


class RealtimeFetcher:
    """实时行情获取器 - 新浪（期货）/ 腾讯（股票）"""

    def __init__(self):
        """初始化行情获取器"""
        self.sina_url = "http://hq.sinajs.cn/list={}"
        self.tencent_url = "https://web.sqt.gtimg.cn/utf8/q={}"

    def get_quote(self, symbol: str) -> Dict:
        """
        获取实时行情

        Args:
            symbol: 品种代码（如 'rb2401.SHFE', '000001.SZ'）

        Returns:
            行情数据字典，包含 price, open, high, low, volume 等
        """
        if not symbol or '.' not in symbol:
            return self._empty_quote(symbol)

        code, exchange = symbol.split('.')
        exchange = exchange.upper()

        # 期货：使用新浪API
        if exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
            return self._fetch_sina_future(symbol)

        # 股票：使用腾讯API
        elif exchange in ['SH', 'SZ', 'BJ']:
            return self._fetch_tencent_stock(symbol)

        return self._empty_quote(symbol)

    def _fetch_sina_future(self, symbol: str) -> Dict:
        """
        从新浪获取期货行情

        新浪期货 API 格式：
        var hq_str_nf_RB2505="沪螺纹钢2505,开盘价,昨收,最新价,最高,最低,买一,卖一,成交量,持仓量,日期,时间,...";
        """
        try:
            code = symbol.split('.')[0]
            future_code = f"nf_{code.upper()}"
            url = self.sina_url.format(future_code)

            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0',
                'Referer': 'http://finance.sina.com.cn'
            })

            with urllib.request.urlopen(req, timeout=5) as response:
                data = response.read().decode('gbk', errors='ignore')

            match = re.search(r'"([^"]*)"', data)
            if not match:
                return self._empty_quote(symbol)

            parts = match.group(1).split(',')
            if len(parts) < 12:
                return self._empty_quote(symbol)

            # 解析字段
            # 索引: 0=名称, 1=开盘, 2=昨收, 3=最新, 4=最高, 5=最低,
            #       6=买一, 7=卖一, 8=成交量, 9=持仓量, 10=日期, 11=时间
            result = {
                'symbol': symbol,
                'name': parts[0] if parts else '',
                'open': float(parts[1]) if parts[1] else 0,
                'prev_close': float(parts[2]) if parts[2] else 0,
                'price': float(parts[3]) if parts[3] else 0,
                'high': float(parts[4]) if parts[4] else 0,
                'low': float(parts[5]) if parts[5] else 0,
                'bid_price': float(parts[6]) if parts[6] else 0,
                'ask_price': float(parts[7]) if parts[7] else 0,
                'volume': int(parts[8]) if parts[8] else 0,
                'open_interest': int(parts[9]) if parts[9] else 0,
                'date': parts[10] if len(parts) > 10 else '',
                'time': parts[11] if len(parts) > 11 else '',
                'timestamp': datetime.now().isoformat(),
                'error': False
            }
            return result

        except Exception as e:
            logger.error(f"新浪实时行情获取失败 {symbol}: {e}")
            return self._empty_quote(symbol)

    def _fetch_tencent_stock(self, symbol: str) -> Dict:
        """
        从腾讯获取股票行情

        腾讯股票 API 格式：
        v_sh600000="1~浦发银行~600000~9.59~9.37~9.37~...";
        """
        try:
            code, exchange = symbol.split('.')
            market_map = {'SH': 'sh', 'SZ': 'sz', 'BJ': 'bj'}
            market = market_map.get(exchange.upper(), 'sh')
            stock_code = f"{market}{code}"

            url = self.tencent_url.format(stock_code)
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0'
            })

            with urllib.request.urlopen(req, timeout=5) as response:
                data = response.read().decode('utf-8', errors='ignore')

            match = re.search(r'v_[^=]+="([^"]*)"', data)
            if not match:
                return self._empty_quote(symbol)

            parts = match.group(1).split('~')
            if len(parts) < 35:
                return self._empty_quote(symbol)

            # 腾讯 API 字段索引（部分）：
            # 0=市场, 1=名称, 2=代码, 3=最新价, 4=昨收, 5=开盘, 6=成交量,
            # 7=外盘, 8=内盘, 9=买一, 10-18=买二-买十, 19=卖一, 20-28=卖二-卖十,
            # 31=涨跌额, 32=涨跌幅, 33=最高, 34=最低
            result = {
                'symbol': symbol,
                'name': parts[1] if len(parts) > 1 else '',
                'price': float(parts[3]) if parts[3] else 0,
                'prev_close': float(parts[4]) if parts[4] else 0,
                'open': float(parts[5]) if parts[5] else 0,
                'high': float(parts[33]) if len(parts) > 33 and parts[33] else 0,
                'low': float(parts[34]) if len(parts) > 34 and parts[34] else 0,
                'volume': int(parts[6]) if parts[6] else 0,
                'change': float(parts[31]) if len(parts) > 31 and parts[31] else 0,
                'change_pct': float(parts[32]) if len(parts) > 32 and parts[32] else 0,
                'bid_price': float(parts[9]) if len(parts) > 9 and parts[9] else 0,
                'ask_price': float(parts[19]) if len(parts) > 19 and parts[19] else 0,
                'timestamp': datetime.now().isoformat(),
                'error': False
            }
            return result

        except Exception as e:
            logger.error(f"腾讯实时行情获取失败 {symbol}: {e}")
            return self._empty_quote(symbol)

    def _empty_quote(self, symbol: str) -> Dict:
        """返回空行情数据"""
        return {
            'symbol': symbol,
            'price': 0,
            'open': 0,
            'high': 0,
            'low': 0,
            'volume': 0,
            'timestamp': datetime.now().isoformat(),
            'error': True
        }