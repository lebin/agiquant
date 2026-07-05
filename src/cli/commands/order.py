#!/usr/bin/env python3
"""CLI 命令: 订单查询"""
from src.core.utils.logger import logger


def cmd_order(args):
    """订单查询命令入口"""
    if args.order_action == "list":
        _list_orders(args)
    else:
        print("用法: agiquant order list")


def _list_orders(args):
    """列出订单"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        # 检查表是否存在
        tables = db_manager.fetch_all(text(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='orders'"
        ))
        if not tables:
            print("\n订单表尚未创建，请先执行交易\n")
            return

        status_filter = args.status if hasattr(args, 'status') else None
        limit = args.limit if hasattr(args, 'limit') else 20

        query = """
            SELECT o.id, o.symbol, o.side, o.quantity, o.price,
                   o.status, o.order_type, o.created_at, o.plan_id
            FROM orders o
            WHERE 1=1
        """
        params = {}

        if status_filter:
            query += " AND o.status = :status"
            params["status"] = status_filter

        query += " ORDER BY o.created_at DESC LIMIT :limit"
        params["limit"] = limit

        rows = db_manager.fetch_all(text(query), params)

        if not rows:
            print("\n暂无订单记录\n")
            return

        print(f"\n{'时间':<20} {'品种':<12} {'方向':<6} {'数量':>8} {'价格':>10} {'状态':<10}")
        print("─" * 75)
        for r in rows:
            created = str(r.get('created_at', ''))[:19]
            status = r.get('status', '')
            status_color = {
                'filled': '\033[32m',
                'cancelled': '\033[33m',
                'pending': '\033[36m',
            }.get(status, '')
            print(f"  {created:<18} {r['symbol']:<12} {r['side']:<6} "
                  f"{r['quantity']:>8.2f} {r['price']:>10.2f} "
                  f"{status_color}{status:<10}\033[0m")
        print(f"\n  共 {len(rows)} 条记录\n")
    except Exception as e:
        print(f"查询订单失败: {e}")
