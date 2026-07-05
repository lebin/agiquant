#!/usr/bin/env python3
"""CLI 命令: 仿真/实盘交易管理

功能：
1. 交易计划管理（创建/启动/暂停/停止）
2. 仿真交易执行与监控
3. 实盘交易信号审批
4. 调度器状态查看
"""

import json
from datetime import datetime


def cmd_trade(args):
    """交易管理命令入口"""
    if args.trade_action == "plan":
        _plan_action(args)
    elif args.trade_action == "sim":
        _sim_action(args)
    elif args.trade_action == "signal":
        _signal_action(args)
    elif args.trade_action == "scheduler":
        _scheduler_action(args)
    else:
        print("用法: agiquant trade plan|sim|signal|scheduler")


# ============================================================
# 计划管理
# ============================================================

def _plan_action(args):
    """计划管理子命令"""
    if args.plan_action == "create":
        _create_plan(args)
    elif args.plan_action == "list":
        _list_plans(args)
    elif args.plan_action == "status":
        _plan_status(args)
    elif args.plan_action == "start":
        _start_plan(args)
    elif args.plan_action == "pause":
        _pause_plan(args)
    elif args.plan_action == "stop":
        _stop_plan(args)
    else:
        print("用法: agiquant trade plan create|list|status|start|pause|stop")


def _create_plan(args):
    """创建交易计划"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text
        import uuid

        user_id = args.user if hasattr(args, 'user') else "default"
        name = args.name
        capital = args.capital
        mode = args.mode
        strategy_ids = args.strategies.split(',') if args.strategies else []

        # 生成计划ID
        plan_id = f"TP{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        db_manager.execute(text("""
            INSERT INTO trade_plans
            (id, user_id, name, description, initial_capital, current_equity, status, strategy_ids, mode, created_at, updated_at)
            VALUES
            (:id, :user_id, :name, :description, :initial_capital, :initial_capital, 'draft', :strategy_ids, :mode, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """), {
            "id": plan_id,
            "user_id": user_id,
            "name": name,
            "description": f"CLI创建的{mode}交易计划",
            "initial_capital": capital,
            "strategy_ids": json.dumps(strategy_ids) if strategy_ids else None,
            "mode": mode,
        })

        print(f"\n  交易计划已创建:")
        print(f"    ID: {plan_id}")
        print(f"    名称: {name}")
        print(f"    模式: {mode}")
        print(f"    初始资金: {capital:,.2f}")
        print(f"    策略: {', '.join(strategy_ids) if strategy_ids else '未指定'}")
        print()

    except Exception as e:
        print(f"创建交易计划失败: {e}")


def _list_plans(args):
    """列出交易计划"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = args.user if hasattr(args, 'user') else "default"
        status_filter = args.status if hasattr(args, 'status') else None

        if status_filter:
            rows = db_manager.fetch_all(text("""
                SELECT id, name, status, mode, initial_capital, strategy_ids, created_at
                FROM trade_plans
                WHERE user_id = :user_id AND status = :status
                ORDER BY created_at DESC
            """), {"user_id": user_id, "status": status_filter})
        else:
            rows = db_manager.fetch_all(text("""
                SELECT id, name, status, mode, initial_capital, strategy_ids, created_at
                FROM trade_plans
                WHERE user_id = :user_id
                ORDER BY created_at DESC
            """), {"user_id": user_id})

        if not rows:
            print("\n  暂无交易计划\n")
            return

        print(f"\n{'='*80}")
        print(f"  交易计划列表")
        print(f"{'='*80}")
        print(f"  {'ID':<12} {'名称':<20} {'状态':<10} {'模式':<12} {'资金':<15} {'创建时间'}")
        print(f"  {'─'*78}")

        for r in rows:
            created = str(r.get('created_at', ''))[:10]
            strategies = r.get('strategy_ids', '')
            if strategies:
                try:
                    strategies = json.loads(strategies)
                    strategies = f"{len(strategies)}个"
                except:
                    strategies = "-"
            else:
                strategies = "-"

            print(f"  {str(r['id'])[:10]:<12} {r.get('name', 'N/A'):<20} "
                  f"{r.get('status', 'N/A'):<10} {r.get('mode', 'N/A'):<12} "
                  f"{r.get('initial_capital', 0):<15,.0f} {created}")

        print(f"\n  共 {len(rows)} 个计划\n")

    except Exception as e:
        print(f"列出交易计划失败: {e}")


def _plan_status(args):
    """查看计划状态"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        plan_id = args.plan_id

        row = db_manager.fetch_one(text("""
            SELECT * FROM trade_plans WHERE id = :id
        """), {"id": plan_id})

        if not row:
            print(f"  未找到交易计划: {plan_id}")
            return

        plan = dict(row)

        print(f"\n{'='*60}")
        print(f"  交易计划详情 - {plan_id}")
        print(f"{'='*60}")
        print(f"  名称: {plan.get('name', 'N/A')}")
        print(f"  状态: {plan.get('status', 'N/A')}")
        print(f"  模式: {plan.get('mode', 'N/A')}")
        print(f"  初始资金: {plan.get('initial_capital', 0):,.2f}")
        print(f"  当前净值: {plan.get('current_equity', 0):,.2f}")

        # 解析策略列表
        strategy_ids = plan.get('strategy_ids', '')
        if strategy_ids:
            try:
                strategy_ids = json.loads(strategy_ids)
                print(f"  关联策略: {', '.join(strategy_ids)}")
            except:
                print(f"  关联策略: {strategy_ids}")
        else:
            print(f"  关联策略: 未指定")

        # 查询子计划
        sub_plans = db_manager.fetch_all(text("""
            SELECT id, name, weight, assigned_markets, status
            FROM sub_plans
            WHERE plan_id = :plan_id
        """), {"plan_id": plan_id})

        if sub_plans:
            print(f"\n  子计划:")
            for sp in sub_plans:
                print(f"    {sp['id']}: 名称={sp.get('name', 'N/A')}, "
                      f"权重={sp.get('weight', 0)}%, 状态={sp.get('status', 'N/A')}")

        print()

    except Exception as e:
        print(f"查看计划状态失败: {e}")


def _start_plan(args):
    """启动交易计划"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        plan_id = args.plan_id

        # 检查计划是否存在
        row = db_manager.fetch_one(text("""
            SELECT id, status FROM trade_plans WHERE id = :id
        """), {"id": plan_id})

        if not row:
            print(f"  未找到交易计划: {plan_id}")
            return

        if row['status'] == 'active':
            print(f"  计划 {plan_id} 已处于运行状态")
            return

        # 更新状态
        db_manager.execute(text("""
            UPDATE trade_plans SET status = 'active', updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """), {"id": plan_id})

        print(f"\n  交易计划已启动: {plan_id}")
        print(f"  状态: active")
        print()

    except Exception as e:
        print(f"启动交易计划失败: {e}")


def _pause_plan(args):
    """暂停交易计划"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        plan_id = args.plan_id

        row = db_manager.fetch_one(text("""
            SELECT id, status FROM trade_plans WHERE id = :id
        """), {"id": plan_id})

        if not row:
            print(f"  未找到交易计划: {plan_id}")
            return

        if row['status'] != 'active':
            print(f"  计划 {plan_id} 当前状态为 {row['status']}，无法暂停")
            return

        db_manager.execute(text("""
            UPDATE trade_plans SET status = 'paused', updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """), {"id": plan_id})

        print(f"\n  交易计划已暂停: {plan_id}")
        print()

    except Exception as e:
        print(f"暂停交易计划失败: {e}")


def _stop_plan(args):
    """停止（终止）交易计划"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        plan_id = args.plan_id

        row = db_manager.fetch_one(text("""
            SELECT id, status FROM trade_plans WHERE id = :id
        """), {"id": plan_id})

        if not row:
            print(f"  未找到交易计划: {plan_id}")
            return

        if row['status'] == 'terminated':
            print(f"  计划 {plan_id} 已处于终止状态")
            return

        db_manager.execute(text("""
            UPDATE trade_plans SET status = 'terminated', updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """), {"id": plan_id})

        print(f"\n  交易计划已终止: {plan_id}")
        print()

    except Exception as e:
        print(f"停止交易计划失败: {e}")


# ============================================================
# 仿真交易
# ============================================================

def _sim_action(args):
    """仿真交易子命令"""
    if args.sim_action == "start":
        _start_simulation(args)
    elif args.sim_action == "status":
        _sim_status(args)
    elif args.sim_action == "results":
        _sim_results(args)
    else:
        print("用法: agiquant trade sim start|status|results")


def _start_simulation(args):
    """启动仿真交易"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text
        import uuid

        user_id = args.user if hasattr(args, 'user') else "default"
        strategy_id = args.strategy
        symbol = args.symbol
        capital = args.capital

        # 生成计划ID
        plan_id = f"SIM{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        db_manager.execute(text("""
            INSERT INTO trade_plans
            (id, user_id, name, description, initial_capital, current_equity, status, strategy_ids, mode, symbol_filter, created_at, updated_at)
            VALUES
            (:id, :user_id, :name, :description, :initial_capital, :initial_capital, 'active', :strategy_ids, 'simulation', :symbol_filter, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """), {
            "id": plan_id,
            "user_id": user_id,
            "name": f"仿真-{strategy_id}-{symbol}",
            "description": "CLI创建的仿真交易计划",
            "initial_capital": capital,
            "strategy_ids": json.dumps([strategy_id]),
            "symbol_filter": symbol,
        })

        print(f"\n  仿真交易已启动:")
        print(f"    计划ID: {plan_id}")
        print(f"    策略: {strategy_id}")
        print(f"    品种: {symbol}")
        print(f"    初始资金: {capital:,.2f}")
        print(f"    模式: simulation")
        print()
        print(f"  提示: 使用 'agiquant trade sim status {plan_id}' 查看运行状态")
        print()

    except Exception as e:
        print(f"启动仿真交易失败: {e}")


def _sim_status(args):
    """查看仿真状态"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        plan_id = args.plan_id

        row = db_manager.fetch_one(text("""
            SELECT * FROM trade_plans WHERE id = :id AND mode = 'simulation'
        """), {"id": plan_id})

        if not row:
            print(f"  未找到仿真计划: {plan_id}")
            return

        plan = dict(row)

        print(f"\n{'='*60}")
        print(f"  仿真交易状态 - {plan_id}")
        print(f"{'='*60}")
        print(f"  名称: {plan.get('name', 'N/A')}")
        print(f"  状态: {plan.get('status', 'N/A')}")
        print(f"  初始资金: {plan.get('initial_capital', 0):,.2f}")
        print(f"  当前净值: {plan.get('current_equity', 0):,.2f}")

        # 查询今日交易
        trades = db_manager.fetch_all(text("""
            SELECT symbol, side, quantity, price, created_at
            FROM orders
            WHERE plan_id = :plan_id AND DATE(created_at) = DATE('now')
            ORDER BY created_at DESC
            LIMIT 10
        """), {"plan_id": plan_id})

        if trades:
            print(f"\n  今日交易:")
            for t in trades:
                print(f"    {t.get('created_at', '')[:8]} {t.get('symbol', 'N/A'):<12} "
                      f"{t.get('side', 'N/A'):<6} {t.get('quantity', 0):<8} "
                      f"{t.get('price', 0):.2f}")
        else:
            print(f"\n  今日无交易")

        print()

    except Exception as e:
        print(f"查看仿真状态失败: {e}")


def _sim_results(args):
    """查看仿真结果"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        user_id = args.user if hasattr(args, 'user') else "default"
        limit = args.limit if hasattr(args, 'limit') else 10

        rows = db_manager.fetch_all(text("""
            SELECT id, name, initial_capital, current_equity, status, created_at
            FROM trade_plans
            WHERE user_id = :user_id AND mode = 'simulation'
            ORDER BY created_at DESC
            LIMIT :limit
        """), {"user_id": user_id, "limit": limit})

        if not rows:
            print("\n  暂无仿真结果\n")
            return

        print(f"\n{'='*80}")
        print(f"  仿真交易结果")
        print(f"{'='*80}")
        print(f"  {'ID':<12} {'名称':<25} {'初始资金':<15} {'当前净值':<15} {'收益率':<10} {'状态'}")
        print(f"  {'─'*78}")

        for r in rows:
            initial = r.get('initial_capital', 0)
            current = r.get('current_equity', 0)
            if initial > 0:
                pnl_pct = (current - initial) / initial * 100
                pnl_str = f"{pnl_pct:+.2f}%"
            else:
                pnl_str = "N/A"

            print(f"  {str(r['id'])[:10]:<12} {r.get('name', 'N/A'):<25} "
                  f"{initial:<15,.0f} {current:<15,.0f} {pnl_str:<10} {r.get('status', 'N/A')}")

        print(f"\n  共 {len(rows)} 个仿真计划\n")

    except Exception as e:
        print(f"查看仿真结果失败: {e}")


# ============================================================
# 信号审批（LIVE_MANUAL模式）
# ============================================================

def _signal_action(args):
    """信号审批子命令"""
    if args.signal_action == "list":
        _list_pending_signals(args)
    elif args.signal_action == "approve":
        _approve_signal(args)
    elif args.signal_action == "reject":
        _reject_signal(args)
    else:
        print("用法: agiquant trade signal list|approve|reject")


def _list_pending_signals(args):
    """列出待审批信号"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        rows = db_manager.fetch_all(text("""
            SELECT id, signal_id, plan_id, signal_data, status, created_at
            FROM signal_approvals
            WHERE status = 'pending'
            ORDER BY created_at DESC
            LIMIT 20
        """))

        if not rows:
            print("\n  暂无待审批信号\n")
            return

        print(f"\n{'='*70}")
        print(f"  待审批信号")
        print(f"{'='*70}")
        print(f"  {'ID':<12} {'信号ID':<12} {'计划ID':<12} {'状态':<10} {'创建时间'}")
        print(f"  {'─'*68}")

        for r in rows:
            created = str(r.get('created_at', ''))[:16]
            print(f"  {str(r['id'])[:10]:<12} {str(r.get('signal_id', ''))[:10]:<12} "
                  f"{str(r.get('plan_id', ''))[:10]:<12} {r.get('status', 'N/A'):<10} {created}")

        print(f"\n  共 {len(rows)} 个待审批信号\n")

    except Exception as e:
        print(f"列出待审批信号失败: {e}")


def _approve_signal(args):
    """审批通过信号"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        signal_id = args.signal_id

        # 检查信号是否存在
        row = db_manager.fetch_one(text("""
            SELECT id, status FROM signal_approvals WHERE id = :id
        """), {"id": signal_id})

        if not row:
            print(f"  未找到信号: {signal_id}")
            return

        if row['status'] != 'pending':
            print(f"  信号 {signal_id} 状态为 {row['status']}，无法审批")
            return

        # 更新状态
        db_manager.execute(text("""
            UPDATE signal_approvals
            SET status = 'approved', reviewed_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """), {"id": signal_id})

        print(f"\n  信号已审批通过: {signal_id}")
        print(f"  系统将自动执行交易")
        print()

    except Exception as e:
        print(f"审批信号失败: {e}")


def _reject_signal(args):
    """拒绝信号"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        signal_id = args.signal_id

        row = db_manager.fetch_one(text("""
            SELECT id, status FROM signal_approvals WHERE id = :id
        """), {"id": signal_id})

        if not row:
            print(f"  未找到信号: {signal_id}")
            return

        if row['status'] != 'pending':
            print(f"  信号 {signal_id} 状态为 {row['status']}，无法拒绝")
            return

        reason = args.reason if hasattr(args, 'reason') and args.reason else "CLI拒绝"

        db_manager.execute(text("""
            UPDATE signal_approvals
            SET status = 'rejected', reviewed_by = 'cli', reviewed_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """), {"id": signal_id})

        print(f"\n  信号已拒绝: {signal_id}")
        print(f"  原因: {reason}")
        print()

    except Exception as e:
        print(f"拒绝信号失败: {e}")


# ============================================================
# 调度器管理
# ============================================================

def _scheduler_action(args):
    """调度器管理子命令"""
    if args.scheduler_action == "status":
        _scheduler_status(args)
    elif args.scheduler_action == "run":
        _scheduler_run(args)
    else:
        print("用法: agiquant trade scheduler status|run")


def _scheduler_status(args):
    """查看调度器状态"""
    try:
        from src.core.strategy.trading_scheduler import TradingScheduler

        scheduler = TradingScheduler()
        status = scheduler.get_status()

        print(f"\n{'='*60}")
        print(f"  调度器状态")
        print(f"{'='*60}")
        print(f"  当前阶段: {status.get('current_phase', 'N/A')}")
        print(f"  运行状态: {'运行中' if status.get('is_running', False) else '已停止'}")
        print(f"  注册任务数: {status.get('task_count', 0)}")

        # 显示任务列表
        tasks = status.get('tasks', [])
        if tasks:
            print(f"\n  任务列表:")
            for t in tasks:
                last_run = t.get('last_run', '从未运行')
                if last_run and last_run != '从未运行':
                    last_run = str(last_run)[:19]
                print(f"    {t.get('name', 'N/A'):<25} 阶段: {t.get('phase', 'N/A'):<12} "
                      f"上次运行: {last_run}")

        print()

    except Exception as e:
        print(f"查看调度器状态失败: {e}")


def _scheduler_run(args):
    """手动触发调度器任务"""
    try:
        from src.core.strategy.trading_scheduler import TradingScheduler

        scheduler = TradingScheduler()
        phase = args.phase

        print(f"\n  正在触发 {phase} 阶段任务...")
        scheduler.run_now(phase)
        print(f"  {phase} 阶段任务执行完成")
        print()

    except Exception as e:
        print(f"触发调度器任务失败: {e}")
