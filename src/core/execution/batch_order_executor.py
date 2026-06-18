#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/batch_order_executor.py

from typing import Dict, List, Optional
from datetime import datetime
from src.core.execution.executor_factory import ExecutorFactory
from src.core.utils.logger import logger


class BatchOrderExecutor:
    """批量订单执行器"""

    def __init__(self, executor_factory: ExecutorFactory):
        self.executor_factory = executor_factory

    def batch_order(self, orders: List[Dict]) -> List[Dict]:
        """
        批量下单
        orders: [
            {'symbol': 'rb2401.SHFE', 'side': 'buy', 'quantity': 10, 'price': 3800},
            {'symbol': 'm2401.DCE', 'side': 'sell', 'quantity': 5, 'price': 3200}
        ]
        """
        results = []
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        for idx, order in enumerate(orders):
            try:
                symbol = order['symbol']
                executor = self.executor_factory.get_executor(symbol)

                result = executor.order_stock(
                    account=order.get('account', 'default'),
                    stock_code=symbol,
                    order_type=order.get('order_type', 'limit'),
                    order_volume=order['quantity'],
                    price=order.get('price', 0)
                )

                results.append({
                    'batch_id': batch_id,
                    'batch_index': idx,
                    'symbol': symbol,
                    'side': order['side'],
                    'quantity': order['quantity'],
                    'price': order.get('price'),
                    'order_id': result.get('order_id'),
                    'status': 'success',
                    'result': result
                })

            except Exception as e:
                logger.error(f"批量下单失败 {order.get('symbol')}: {e}")
                results.append({
                    'batch_id': batch_id,
                    'batch_index': idx,
                    'symbol': order.get('symbol'),
                    'side': order.get('side'),
                    'quantity': order.get('quantity'),
                    'price': order.get('price'),
                    'status': 'failed',
                    'error': str(e)
                })

        logger.info(f"批量下单完成: {batch_id}, 成功 {len([r for r in results if r['status'] == 'success'])} 笔")
        return results

    def batch_cancel(self, order_ids: List[str]) -> List[Dict]:
        """批量撤单"""
        results = []
        for order_id in order_ids:
            results.append({
                'order_id': order_id,
                'status': 'failed',
                'message': '需实现订单到执行器的映射'
            })
        return results