#!/usr/bin/env python3
"""CLI 命令: 配置管理

功能：
1. 系统参数查询与修改
2. 数据源配置查看
3. 交易接口配置查看
"""

import json
import os


def cmd_config(args):
    """配置管理命令入口"""
    if args.config_action == "show":
        _show_config(args)
    elif args.config_action == "list":
        _list_params(args)
    elif args.config_action == "get":
        _get_param(args)
    elif args.config_action == "set":
        _set_param(args)
    elif args.config_action == "datasource":
        _show_datasource(args)
    elif args.config_action == "exchange":
        _show_exchange(args)
    else:
        print("用法: agiquant config show|list|get|set|datasource|exchange")


def _show_config(args):
    """显示系统配置概览"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        print(f"\n{'='*60}")
        print(f"  AgiQuant 系统配置")
        print(f"{'='*60}")

        # 数据库配置
        db_url = os.environ.get('DATABASE_URL', 'sqlite:///data/trading.db')
        print(f"\n  数据库:")
        print(f"    URL: {db_url[:50]}...")

        # 数据源配置
        try:
            from src.core.data.data_source_factory import data_source_factory
            sources = data_source_factory.list_sources()
            print(f"\n  数据源 ({len(sources)} 个):")
            for s in sources[:5]:
                print(f"    - {s}")
            if len(sources) > 5:
                print(f"    ... 还有 {len(sources) - 5} 个")
        except Exception:
            print(f"\n  数据源: 未配置")

        # 交易接口配置
        try:
            from src.core.broker.broker_factory import broker_factory
            brokers = broker_factory.list_brokers()
            print(f"\n  交易接口 ({len(brokers)} 个):")
            for b in brokers[:5]:
                print(f"    - {b}")
            if len(brokers) > 5:
                print(f"    ... 还有 {len(brokers) - 5} 个")
        except Exception:
            print(f"\n  交易接口: 未配置")

        # 系统参数统计
        try:
            count_result = db_manager.fetch_one(text("""
                SELECT COUNT(*) as count FROM system_params
            """))
            param_count = count_result['count'] if count_result else 0
            print(f"\n  系统参数: {param_count} 个")
        except Exception:
            print(f"\n  系统参数: 未初始化")

        print()

    except Exception as e:
        print(f"显示配置失败: {e}")


def _list_params(args):
    """列出系统参数"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        category = args.category if hasattr(args, 'category') else None

        if category:
            rows = db_manager.fetch_all(text("""
                SELECT param_key, param_value, description, category
                FROM system_params
                WHERE category = :category
                ORDER BY param_key
            """), {"category": category})
        else:
            rows = db_manager.fetch_all(text("""
                SELECT param_key, param_value, description, category
                FROM system_params
                ORDER BY category, param_key
            """))

        if not rows:
            print("\n暂无系统参数\n")
            return

        print(f"\n{'='*70}")
        print(f"  系统参数列表")
        print(f"{'='*70}")
        print(f"  {'参数名':<30} {'值':<20} {'分类':<15} {'说明'}")
        print(f"  {'─'*68}")

        current_category = None
        for r in rows:
            cat = r.get('category', 'default')
            if cat != current_category:
                if current_category is not None:
                    print()
                current_category = cat

            value = r.get('param_value', '')
            if len(str(value)) > 18:
                value = str(value)[:15] + '...'
            desc = r.get('description', '') or ''
            if len(desc) > 20:
                desc = desc[:17] + '...'

            print(f"  {r['param_key']:<30} {value:<20} {cat:<15} {desc}")

        print(f"\n  共 {len(rows)} 个参数\n")

    except Exception as e:
        print(f"查询系统参数失败: {e}")


def _get_param(args):
    """获取单个参数值"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        key = args.key

        row = db_manager.fetch_one(text("""
            SELECT param_key, param_value, description, category
            FROM system_params
            WHERE param_key = :key
        """), {"key": key})

        if not row:
            print(f"参数不存在: {key}")
            return

        print(f"\n  参数: {row['param_key']}")
        print(f"  值: {row['param_value']}")
        print(f"  分类: {row.get('category', 'N/A')}")
        print(f"  说明: {row.get('description', 'N/A')}")
        print()

    except Exception as e:
        print(f"获取参数失败: {e}")


def _set_param(args):
    """设置参数值"""
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text

        key = args.key
        value = args.value

        # 检查参数是否存在
        existing = db_manager.fetch_one(text("""
            SELECT param_key FROM system_params WHERE param_key = :key
        """), {"key": key})

        if existing:
            db_manager.execute(text("""
                UPDATE system_params SET param_value = :value, updated_at = CURRENT_TIMESTAMP
                WHERE param_key = :key
            """), {"key": key, "value": value})
            print(f"参数已更新: {key} = {value}")
        else:
            db_manager.execute(text("""
                INSERT INTO system_params (param_key, param_value, category, created_at, updated_at)
                VALUES (:key, :value, 'cli', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """), {"key": key, "value": value})
            print(f"参数已创建: {key} = {value}")

    except Exception as e:
        print(f"设置参数失败: {e}")


def _show_datasource(args):
    """显示数据源配置"""
    try:
        from src.core.data.data_source_factory import data_source_factory

        print(f"\n{'='*60}")
        print(f"  数据源配置")
        print(f"{'='*60}")

        sources = data_source_factory.list_sources()
        if not sources:
            print("\n  未配置数据源\n")
            return

        for name in sources:
            try:
                source = data_source_factory.get_source(name)
                print(f"\n  数据源: {name}")
                print(f"    类型: {type(source).__name__}")
                if hasattr(source, 'description'):
                    print(f"    说明: {source.description}")
            except Exception as e:
                print(f"\n  数据源: {name} (加载失败: {e})")

        print()

    except Exception as e:
        print(f"显示数据源配置失败: {e}")


def _show_exchange(args):
    """显示交易所配置"""
    try:
        from src.config.futures_config_manager import FuturesConfigManager

        manager = FuturesConfigManager()

        print(f"\n{'='*60}")
        print(f"  期货交易所配置")
        print(f"{'='*60}")

        # 按交易所分组统计
        exchange_stats = {}
        for symbol, config in manager._config.items():
            exchange = config.get('exchange', 'unknown')
            if exchange not in exchange_stats:
                exchange_stats[exchange] = 0
            exchange_stats[exchange] += 1

        print(f"\n  交易所品种统计:")
        for exchange, count in sorted(exchange_stats.items()):
            print(f"    {exchange.upper()}: {count} 个品种")

        # 显示部分品种示例
        print(f"\n  品种示例:")
        shown = 0
        for symbol, config in manager._config.items():
            if shown >= 5:
                break
            print(f"    {symbol:<15} 交易所: {config.get('exchange', 'N/A'):<6} "
                  f"乘数: {config.get('multiplier', 'N/A')}")
            shown += 1

        print(f"\n  共 {len(manager._config)} 个品种\n")

    except Exception as e:
        print(f"显示交易所配置失败: {e}")
