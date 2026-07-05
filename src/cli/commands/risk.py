#!/usr/bin/env python3
"""CLI 命令: 风控状态查询"""


def cmd_risk(args):
    """风控查询命令入口"""
    if args.risk_action == "status":
        _show_status(args)
    elif args.risk_action == "rules":
        _list_rules(args)
    else:
        print("用法: agiquant risk status|rules")


def _show_status(args):
    """查看风控状态"""
    try:
        from src.core.risk.n_value_engine import NValueEngine
        from src.core.risk.circuit_breaker_engine import CircuitBreakerEngine
        from src.core.risk.monthly_frequency_breaker import MonthlyFrequencyBreaker

        n_engine = NValueEngine()
        cb_engine = CircuitBreakerEngine()
        mf_breaker = MonthlyFrequencyBreaker()

        n_value = n_engine.calculate_n_value(1_000_000)

        print(f"\n{'='*50}")
        print(f"  风控状态")
        print(f"{'='*50}")
        print(f"  N值引擎:")
        print(f"    当前N值: {n_value:,.2f}")
        print(f"    N值比例: {n_engine.current_ratio*100:.1f}%")
        print(f"    是否缩减: {'是' if n_engine.is_reduced else '否'}")
        print(f"    连续亏损: {n_engine.consecutive_losses} 次")
        print(f"\n  熔断引擎:")
        print(f"    当前级别: {cb_engine.current_level.value}")
        print(f"\n  月度频率:")
        print(f"    本月开仓: {mf_breaker.get_monthly_count('default')} 次")
        print(f"    上限: 10 次")
        print()
    except Exception as e:
        print(f"查询风控状态失败: {e}")


def _list_rules(args):
    """列出风控规则"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        rows = db_manager.fetch_all(text("""
            SELECT id, name, rule_type, is_active, priority
            FROM risk_rules
            ORDER BY priority DESC
        """))

        if not rows:
            print("\n暂无风控规则\n")
            return

        print(f"\n{'ID':<6} {'名称':<25} {'类型':<20} {'状态':<8} {'优先级'}")
        print("─" * 70)
        for r in rows:
            active = "启用" if r.get('is_active') else "禁用"
            print(f"  {r['id']:<4} {r['name']:<25} {r['rule_type']:<20} {active:<8} {r.get('priority', 0)}")
        print(f"\n  共 {len(rows)} 条规则\n")
    except Exception as e:
        print(f"查询风控规则失败: {e}")
