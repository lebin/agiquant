#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/builtin_data/realtime_simulator.py

import time
import threading
import random
from datetime import datetime
from typing import Dict, List, Callable, Optional
from src.core.utils.logger import logger


class RealtimeSimulator:
    """实时行情模拟器 - 备用方案"""

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._latest_quotes: Dict[str, Dict] = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._interval = 1.0

    def start(self):
        """启动行情模拟器"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("实时行情模拟器已启动")

    def stop(self):
        """停止行情模拟器"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None
        logger.info("实时行情模拟器已停止")

    def subscribe(self, symbol: str, callback: Callable):
        """订阅行情"""
        if symbol not in self._subscribers:
            self._subscribers[symbol] = []
        self._subscribers[symbol].append(callback)

        if symbol not in self._latest_quotes:
            self._latest_quotes[symbol] = self._generate_quote(symbol)

        logger.info(f"订阅行情: {symbol}")

    def unsubscribe(self, symbol: str, callback: Optional[Callable] = None):
        """取消订阅"""
        if symbol not in self._subscribers:
            return
        if callback:
            self._subscribers[symbol] = [cb for cb in self._subscribers[symbol] if cb != callback]
        else:
            self._subscribers[symbol] = []
        logger.info(f"取消订阅行情: {symbol}")

    def get_quote(self, symbol: str) -> Dict:
        """获取当前行情"""
        if symbol not in self._latest_quotes:
            self._latest_quotes[symbol] = self._generate_quote(symbol)
        return self._latest_quotes[symbol]

    def _run(self):
        """主循环"""
        while self._running:
            for symbol, callbacks in self._subscribers.items():
                if not callbacks:
                    continue
                quote = self._update_quote(symbol)
                self._latest_quotes[symbol] = quote
                for cb in callbacks:
                    try:
                        cb(quote)
                    except Exception as e:
                        logger.error(f"行情回调执行失败: {e}")
            time.sleep(self._interval)

    def _generate_quote(self, symbol: str) -> Dict:
        """生成初始行情"""
        base_price = 100
        if '.' in symbol:
            code = symbol.split('.')[0]
            if code.startswith('000') or code.startswith('6'):
                base_price = random.uniform(10, 50)
            else:
                base_price = random.uniform(2000, 5000)

        return {
            'symbol': symbol,
            'last_price': base_price,
            'bid_price': base_price * 0.998,
            'ask_price': base_price * 1.002,
            'high': base_price * 1.01,
            'low': base_price * 0.99,
            'open': base_price,
            'close': base_price,
            'volume': random.randint(100, 1000),
            'timestamp': datetime.now().isoformat(),
        }

    def _update_quote(self, symbol: str) -> Dict:
        """更新行情"""
        quote = self._latest_quotes.get(symbol)
        if not quote:
            return self._generate_quote(symbol)

        change = random.uniform(-2, 2)
        new_price = max(1, quote['last_price'] + change)

        quote['last_price'] = round(new_price, 2)
        quote['bid_price'] = round(new_price * 0.998, 2)
        quote['ask_price'] = round(new_price * 1.002, 2)
        quote['high'] = max(quote['high'], new_price)
        quote['low'] = min(quote['low'], new_price)
        quote['volume'] = quote.get('volume', 0) + random.randint(10, 100)
        quote['timestamp'] = datetime.now().isoformat()

        return quote