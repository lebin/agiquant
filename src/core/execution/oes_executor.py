#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/oes_executor.py

"""
宽睿OES交易执行器（股票 - 极速交易）

功能：
1. 下单（仅股票）
2. 撤单
3. 获取持仓

依赖：
    无第三方依赖（使用 Python 标准库 socket）

认证方式：
    user_id + password

设计原则：
- 懒加载：仅在首次调用时初始化
- 启动时不做任何认证
"""

import socket
import json
from typing import Dict, Optional
import pandas as pd
from datetime import datetime
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger


class OESExecutor(BaseExecutor):
    """宽睿OES交易执行器（仅股票）"""

    def __init__(self, host: str, port: int, user_id: str, password: str, account_id: str):
        """
        初始化宽睿OES执行器

        Args:
            host: OES 服务器地址
            port: OES 服务器端口
            user_id: 用户ID
            password: 密码
            account_id: 资金账号
        """
        self.host = host
        self.port = port
        self.user_id = user_id
        self.password = password
        self.account_id = account_id
        self._socket = None
        self._connected = False
        self._login_success = False

    def _ensure_connected(self):
        """确保已连接（懒加载认证）"""
        if self._connected and self._login_success:
            return

        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.connect((self.host, self.port))

            login_msg = json.dumps({
                'type': 'login',
                'user_id': self.user_id,
                'password': self.password,
                'account_id': self.account_id
            })
            self._socket.send(login_msg.encode())

            resp = self._socket.recv(4096)
            if 'success' in resp.decode():
                self._connected = True
                self._login_success = True
                logger.info(f"宽睿OES交易连接成功 (host={self.host}:{self.port})")
            else:
                raise Exception(f"登录失败: {resp.decode()}")

        except Exception as e:
            self._connected = False
            self._login_success = False
            logger.error(f"宽睿OES交易连接失败: {e}")
            raise RuntimeError(f"宽睿OES连接失败: {e}")

    def order_stock(self, account: str, stock_code: str, order_type: str,
                   order_volume: int, price: float = 0) -> Dict:
        """下单（仅股票）"""
        self._ensure_connected()

        if not self._is_stock(stock_code):
            return {'status': 'failed', 'error': f'OES不支持期货: {stock_code}'}

        try:
            order_msg = json.dumps({
                'type': 'order',
                'account': account or self.account_id,
                'symbol': stock_code,
                'order_type': order_type,
                'volume': order_volume,
                'price': price,
                'timestamp': datetime.now().isoformat()
            })
            self._socket.send(order_msg.encode())

            resp = self._socket.recv(4096)
            data = json.loads(resp.decode())

            return {
                'order_id': data.get('order_id'),
                'status': 'submitted',
                'symbol': stock_code,
                'order_volume': order_volume,
                'price': price
            }

        except Exception as e:
            logger.error(f"宽睿OES下单失败: {e}")
            return {'status': 'failed', 'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self._connected:
            return False

        try:
            cancel_msg = json.dumps({'type': 'cancel', 'order_id': order_id})
            self._socket.send(cancel_msg.encode())
            resp = self._socket.recv(4096)
            data = json.loads(resp.decode())
            return data.get('success', False)
        except Exception as e:
            logger.error(f"宽睿OES撤单失败: {e}")
            return False

    def get_positions(self) -> pd.DataFrame:
        """获取持仓"""
        if not self._connected:
            return pd.DataFrame()

        try:
            pos_msg = json.dumps({'type': 'positions', 'account': self.account_id})
            self._socket.send(pos_msg.encode())
            resp = self._socket.recv(4096)
            data = json.loads(resp.decode())
            return pd.DataFrame(data.get('positions', []))
        except Exception as e:
            logger.error(f"宽睿OES获取持仓失败: {e}")
            return pd.DataFrame()

    def reconnect(self):
        """重新连接"""
        logger.info("宽睿OES主动重连中...")
        self._connected = False
        self._login_success = False
        try:
            self._socket.close()
        except Exception:
            pass
        self._socket = None
        self._ensure_connected()

    def _is_stock(self, symbol: str) -> bool:
        return '.' in symbol and symbol.split('.')[1].upper() in ['SH', 'SZ']