#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/oes_adapter.py

import socket
import json
import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class OESAdapter(BaseDataSource):
    """宽睿OES数据源适配器（仅股票实时行情）"""

    def __init__(self, host: str, port: int, user_id: str, password: str):
        self.host = host
        self.port = port
        self.user_id = user_id
        self.password = password
        self._socket = None
        self._tick_cache = {}
        self._connect()

    def _connect(self):
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.connect((self.host, self.port))
            login_msg = json.dumps({'type': 'login', 'user_id': self.user_id, 'password': self.password})
            self._socket.send(login_msg.encode())
            resp = self._socket.recv(4096)
            if 'success' in resp.decode():
                logger.info(f"宽睿OES数据连接成功 (host={self.host}:{self.port})")
            else:
                raise Exception(f"登录失败: {resp.decode()}")
        except Exception as e:
            logger.error(f"宽睿OES数据连接失败: {e}")
            raise

    def get_full_tick(self, symbols: List[str]) -> Dict:
        """获取实时行情（仅股票）"""
        result = {}
        for sym in symbols:
            if not self._is_stock(sym):
                result[sym] = None
                continue
            try:
                req_msg = json.dumps({'type': 'tick', 'symbol': sym})
                self._socket.send(req_msg.encode())
                resp = self._socket.recv(4096)
                data = json.loads(resp.decode())
                result[sym] = {
                    'symbol': sym,
                    'last_price': data.get('last_price'),
                    'bid_price': data.get('bid_price'),
                    'ask_price': data.get('ask_price'),
                    'volume': data.get('volume'),
                    'high': data.get('high'),
                    'low': data.get('low'),
                    'open': data.get('open'),
                    'close': data.get('close'),
                    'timestamp': datetime.now().isoformat()
                }
            except Exception as e:
                logger.error(f"获取行情失败 {sym}: {e}")
                result[sym] = None
        return result

    def get_history(self, symbol: str, frequency: str = "1d",
                   start_time: Optional[str] = None,
                   end_time: Optional[str] = None,
                   fields: Optional[List[str]] = None) -> pd.DataFrame:
        """宽睿OES不提供历史数据"""
        raise NotImplementedError("宽睿OES不提供历史数据")

    def check_health(self) -> bool:
        """健康检查"""
        try:
            self._socket.send(json.dumps({'type': 'ping'}).encode())
            resp = self._socket.recv(4096)
            return 'pong' in resp.decode()
        except Exception:
            return False

    def reconnect(self):
        """重新连接"""
        try:
            self._socket.close()
        except Exception:
            pass
        self._socket = None
        self._connect()

    def _is_stock(self, symbol: str) -> bool:
        return '.' in symbol and symbol.split('.')[1].upper() in ['SH', 'SZ']