#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/batch_order_executor.py

"""
批量订单执行器

功能：
1. 批量下单
2. 批量撤单
3. 统一管理批量订单的执行状态

设计原则：
- 不依赖任何第三方数据源 SDK
- 订单按品种路由到对应的执行器
"""

from typing import Dict, List, Optional
from datetime import datetime
from src.core.execution.executor_factory import ExecutorFactory
from src.core.utils.logger import logger


class BatchOrderExecutor:
    """批量订单执行器"""

    def __init__(self, executor_factory: ExecutorFactory):
        """
        初始化批量订单执行器

        Args:
            executor_factory: 执行器工厂
        """
        self.executor_factory = executor_factory

    def batch_order(self, orders: List[Dict]) -> List[Dict]:
        """
        批量下单

        Args:
            orders: 订单列表，每个订单包含:
                - symbol: 品种代码
                - side: 方向（buy/sell）
                - quantity: 数量
                - price: 价格（可选）
                - order_type: 订单类型（limit/market）
                - account: 账户ID（可选）

        Returns:
            每个订单的执行结果列表
        """
        results = []
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        for idx, order in enumerate(orders):
            try:
                symbol = order.get('symbol')
                if not symbol:
                    raise ValueError("订单缺少 symbol 字段")

                executor = self.executor_factory.get_executor(symbol)

                result = executor.order_stock(
                    account=order.get('account', 'default'),
                    stock_code=symbol,
                    order_type=order.get('order_type', 'limit'),
                    order_volume=order.get('quantity', 0),
                    price=order.get('price', 0)
                )

                results.append({
                    'batch_id': batch_id,
                    'batch_index': idx,
                    'symbol': symbol,
                    'side': order.get('side', 'buy'),
                    'quantity': order.get('quantity', 0),
                    'price': order.get('price', 0),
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

        success_count = len([r for r in results if r['status'] == 'success'])
        logger.info(f"批量下单完成: {batch_id}, 成功 {success_count}/{len(orders)} 笔")
        return results

    def batch_cancel(self, order_ids: List[str]) -> List[Dict]:
        """
        批量撤单

        Args:
            order_ids: 订单ID列表

        Returns:
            每个撤单操作的结果列表
        """
        results = []
        for order_id in order_ids:
            results.append({
                'order_id': order_id,
                'status': 'failed',
                'message': '批量撤单需要提供执行器信息'
            })
        return results