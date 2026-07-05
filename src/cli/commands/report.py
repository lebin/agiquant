#!/usr/bin/env python3
"""CLI 命令: 报表管理

功能：
1. 回测报告查询与生成
2. 绩效报告查询
3. 交易分析报告
"""

import json
from datetime import datetime, timedelta


def cmd_report(args):
    """报表管理命令入口"""
    if args.report_action == "backtest":
        _backtest_report(args)
    elif args.report_action == "summary":
        _backtest_summary(args)
    elif args.report_action == "trades":
        _trade_report(args)
    elif args.report_action == "performance":
        _performance_report(args)
    else:
        print("用法: agiquant report backtest|summary|trades|performance")


def _backtest_report(args):
    """回测报告查询"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        task_id = args.task_id

        row = db_manager.fetch_one(text("""
            SELECT * FROM backtest_tasks WHERE id = :id
        """), {"id": task_id})

        if not row:
            print(f"未找到回测任务: {task_id}")
            return

        task = dict(row)
        result = {}
        if task.get('result'):
            try:
                result = json.loads(task['result'])
            except:
                result = {}

        print(f"\n{'='*60}")
        print(f"  回测报告 - {task_id}")
        print(f"{'='*60}")
        print(f"  品种: {task.get('symbol', 'N/A')}")
        print(f"  策略: {task.get('strategy_id', 'N/A')}")
        print(f"  区间: {task.get('start_date', 'N/A')} ~ {task.get('end_date', 'N/A')}")
        print(f"  初始资金: {task.get('initial_capital', 0):,.2f}")
        print(f"  状态: {task.get('status', 'N/A')}")
        print(f"\n  绩效指标:")
        print(f"    总收益率: {result.get('total_return', 0):.2f}%")
        print(f"    年化收益率: {result.get('annualized_return', 0):.2f}%")
        print(f"    夏普比率: {result.get('sharpe_ratio', 0):.2f}")
        print(f"    最大回撤: {result.get('max_drawdown', 0):.2f}%")
        print(f"    交易次数: {result.get('total_trades', 0)}")

        # 查询交易明细
        trades = db_manager.get_backtest_trades(task_id)
        if trades:
            print(f"\n  交易明细 (共 {len(trades)} 笔):")
            print(f"  {'#':<4} {'方向':<6} {'开仓价':<10} {'平仓价':<10} {'盈亏':<12} {'收益率'}")
            print(f"  {'─'*56}")
            for i, t in enumerate(trades[:10], 1):
                direction = "做多" if t.get('direction') == 'long' else "做空"
                pnl = t.get('pnl', 0)
                pnl_class = "+" if pnl >= 0 else ""
                print(f"  {i:<4} {direction:<6} {t.get('entry_price', 0):<10.2f} "
                      f"{t.get('exit_price', 0):<10.2f} {pnl_class}{pnl:<11.2f} "
                      f"{t.get('return_pct', 0):.2f}%")
            if len(trades) > 10:
                print(f"  ... 还有 {len(trades) - 10} 笔交易")
        print()

    except Exception as e:
        print(f"查询回测报告失败: {e}")


def _backtest_summary(args):
    """回测汇总统计"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        # 统计回测任务
        count_result = db_manager.fetch_one(text("""
            SELECT COUNT(*) as total_tasks FROM backtest_tasks
        """))
        total_tasks = count_result['total_tasks'] if count_result else 0

        # 统计交易明细
        trade_count_result = db_manager.fetch_one(text("""
            SELECT COUNT(*) as total_trades FROM backtest_trades
        """))
        total_trades = trade_count_result['total_trades'] if trade_count_result else 0

        # 按策略分组统计
        strategy_stats = db_manager.fetch_all(text("""
            SELECT strategy_id, COUNT(*) as count
            FROM backtest_tasks
            WHERE strategy_id IS NOT NULL
            GROUP BY strategy_id
            ORDER BY count DESC
            LIMIT 10
        """))

        # 最近5个回测
        recent_tasks = db_manager.fetch_all(text("""
            SELECT id, symbol, strategy_id, status, created_at
            FROM backtest_tasks
            ORDER BY created_at DESC
            LIMIT 5
        """))

        print(f"\n{'='*60}")
        print(f"  回测汇总统计")
        print(f"{'='*60}")
        print(f"  总回测次数: {total_tasks}")
        print(f"  总交易笔数: {total_trades}")

        if strategy_stats:
            print(f"\n  策略使用统计:")
            for s in strategy_stats:
                print(f"    {s['strategy_id']}: {s['count']} 次")

        if recent_tasks:
            print(f"\n  最近回测:")
            for t in recent_tasks:
                created = t.get('created_at', '')
                if isinstance(created, str) and len(created) > 10:
                    created = created[:10]
                print(f"    {t['id']:<30} {t.get('symbol', 'N/A'):<10} {t.get('status', 'N/A'):<10} {created}")
        print()

    except Exception as e:
        print(f"查询回测汇总失败: {e}")


def _trade_report(args):
    """交易明细报告"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        # 构建查询条件
        conditions = []
        params = {"limit": args.limit if hasattr(args, 'limit') else 20}

        if hasattr(args, 'task_id') and args.task_id:
            conditions.append("task_id = :task_id")
            params["task_id"] = args.task_id

        if hasattr(args, 'symbol') and args.symbol:
            conditions.append("symbol = :symbol")
            params["symbol"] = args.symbol

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        rows = db_manager.fetch_all(text(f"""
            SELECT trade_id, task_id, symbol, entry_date, exit_date,
                   entry_price, exit_price, pnl, return_pct, direction
            FROM backtest_trades
            WHERE {where_clause}
            ORDER BY entry_date DESC
            LIMIT :limit
        """), params)

        if not rows:
            print("\n暂无交易记录\n")
            return

        print(f"\n{'='*80}")
        print(f"  交易明细报告")
        print(f"{'='*80}")
        print(f"  {'交易ID':<20} {'品种':<10} {'方向':<6} {'开仓价':<10} {'平仓价':<10} {'盈亏':<12} {'收益率'}")
        print(f"  {'─'*78}")

        for r in rows:
            direction = "做多" if r.get('direction') == 'long' else "做空"
            pnl = r.get('pnl', 0)
            pnl_class = "+" if pnl >= 0 else ""
            trade_id = r.get('trade_id', '')[:18]
            print(f"  {trade_id:<20} {r.get('symbol', 'N/A'):<10} {direction:<6} "
                  f"{r.get('entry_price', 0):<10.2f} {r.get('exit_price', 0):<10.2f} "
                  f"{pnl_class}{pnl:<11.2f} {r.get('return_pct', 0):.2f}%")

        print(f"\n  共 {len(rows)} 笔交易\n")

    except Exception as e:
        print(f"查询交易明细失败: {e}")


def _performance_report(args):
    """绩效报告"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        # 获取账户绩效
        accounts = db_manager.fetch_all(text("""
            SELECT id, name, balance, equity, unrealized_pnl
            FROM accounts
            WHERE status = 'active'
            LIMIT 5
        """))

        if not accounts:
            print("\n暂无活跃账户\n")
            return

        print(f"\n{'='*60}")
        print(f"  账户绩效报告")
        print(f"{'='*60}")

        for acc in accounts:
            print(f"\n  账户: {acc.get('name', 'N/A')} ({acc.get('id', 'N/A')})")
            print(f"    余额: {acc.get('balance', 0):,.2f}")
            print(f"    净值: {acc.get('equity', 0):,.2f}")
            print(f"    未实现盈亏: {acc.get('unrealized_pnl', 0):,.2f}")

        # 获取持仓统计
        positions = db_manager.fetch_all(text("""
            SELECT symbol, direction, quantity, avg_price, unrealized_pnl
            FROM positions
            WHERE quantity > 0
            ORDER BY unrealized_pnl DESC
            LIMIT 10
        """))

        if positions:
            print(f"\n  当前持仓:")
            print(f"  {'品种':<12} {'方向':<6} {'数量':<8} {'均价':<10} {'未实现盈亏'}")
            print(f"  {'─'*50}")
            for p in positions:
                direction = "做多" if p.get('direction') == 'long' else "做空"
                pnl = p.get('unrealized_pnl', 0)
                pnl_class = "+" if pnl >= 0 else ""
                print(f"  {p.get('symbol', 'N/A'):<12} {direction:<6} {p.get('quantity', 0):<8} "
                      f"{p.get('avg_price', 0):<10.2f} {pnl_class}{pnl:,.2f}")

        print()

    except Exception as e:
        print(f"查询绩效报告失败: {e}")
