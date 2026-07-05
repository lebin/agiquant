#!/usr/bin/env python3
"""CLI 命令: 持仓查询"""
from src.core.utils.logger import logger


def cmd_position(args):
    """持仓查询命令入口"""
    if args.position_action == "list":
        _list_positions(args)
    else:
        print("用法: agiquant position list")


def _list_positions(args):
    """列出持仓"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        # 检查表是否存在
        tables = db_manager.fetch_all(text(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='positions'"
        ))
        if not tables:
            print("\n持仓表尚未创建，请先执行交易\n")
            return

        symbol_filter = args.symbol if hasattr(args, 'symbol') else None

        query = """
            SELECT p.id, p.symbol, p.direction, p.quantity, p.entry_price,
                   p.current_price, p.unrealized_pnl, p.status,
                   p.created_at, p.plan_id
            FROM positions p
            WHERE p.status = 'open'
        """
        params = {}

        if symbol_filter:
            query += " AND p.symbol = :symbol"
            params["symbol"] = symbol_filter

        query += " ORDER BY p.created_at DESC"

        rows = db_manager.fetch_all(text(query), params)

        if not rows:
            print("\n当前无持仓\n")
            return

        print(f"\n{'品种':<12} {'方向':<6} {'数量':>10} {'入场价':>10} {'现价':>10} {'盈亏':>12} {'计划'}")
        print("─" * 80)
        total_pnl = 0
        for r in rows:
            pnl = r.get('unrealized_pnl', 0) or 0
            total_pnl += pnl
            color = "\033[32m" if pnl >= 0 else "\033[31m"
            print(f"  {r['symbol']:<10} {r['direction']:<6} {r['quantity']:>10.2f} "
                  f"{r['entry_price']:>10.2f} {r['current_price'] or 0:>10.2f} "
                  f"{color}{pnl:>+12.2f}\033[0m {r.get('plan_id', '')[:8]}")

        print(f"\n  持仓数: {len(rows)}    总浮盈: {total_pnl:+,.2f}\n")
    except Exception as e:
        print(f"查询持仓失败: {e}")
