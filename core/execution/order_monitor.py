#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


import time
import threading
from typing import Dict, Optional
from datetime import datetime
from core.execution.executor_factory import ExecutorFactory
from core.utils.logger import logger

class OrderMonitor:
    """订单监控器"""
    
    def __init__(self, executor_factory: ExecutorFactory, timeout_seconds: int = 30, max_retries: int = 3):
        self.executor_factory = executor_factory
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._pending_orders = {}
        self._stop_flag = False
        self._monitor_thread = None
        
    def start_monitor(self):
        """启动监控线程"""
        if self._monitor_thread is not None:
            return
            
        def monitor_loop():
            while not self._stop_flag:
                time.sleep(5)
                self._check_pending_orders()
                
        self._monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("订单监控已启动")
        
    def _check_pending_orders(self):
        """检查待成交订单"""
        now = datetime.now()
        for order_id, order_data in list(self._pending_orders.items()):
            elapsed = (now - order_data['created_at']).total_seconds()
            if elapsed > self.timeout_seconds:
                logger.warning(f"订单超时: {order_id}, 准备重发")
                self._handle_timeout(order_id, order_data)
                
    def _handle_timeout(self, order_id: str, order_data: Dict):
        """处理超时订单"""
        # 撤单
        executor = self.executor_factory.get_executor(order_data['symbol'])
        executor.cancel_order(order_id)
        
        # 检查重发次数
        retry_count = order_data.get('retry_count', 0) + 1
        if retry_count <= self.max_retries:
            logger.info(f"订单重发 ({retry_count}/{self.max_retries})")
            # 重发订单
            new_order = executor.order_stock(
                account=order_data['account'],
                stock_code=order_data['symbol'],
                order_type=order_data['order_type'],
                order_volume=order_data['order_volume'],
                price=order_data['price']
            )
            self._pending_orders[new_order['order_id']] = {
                'account': order_data['account'],
                'symbol': order_data['symbol'],
                'order_type': order_data['order_type'],
                'order_volume': order_data['order_volume'],
                'price': order_data['price'],
                'created_at': datetime.now(),
                'retry_count': retry_count
            }
        else:
            logger.error(f"订单重发失败，已达最大重试次数: {order_id}")
        del self._pending_orders[order_id]
        
    def register_order(self, order_id: str, order_data: Dict):
        """注册待监控订单"""
        self._pending_orders[order_id] = {
            'account': order_data.get('account'),
            'symbol': order_data.get('symbol'),
            'order_type': order_data.get('order_type'),
            'order_volume': order_data.get('order_volume'),
            'price': order_data.get('price'),
            'created_at': datetime.now(),
            'retry_count': 0
        }
        
    def stop_monitor(self):
        """停止监控"""
        self._stop_flag = True
        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)
            self._monitor_thread = None
        logger.info("订单监控已停止")