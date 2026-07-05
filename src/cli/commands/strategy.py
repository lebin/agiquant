#!/usr/bin/env python3
"""CLI 命令: 策略管理"""
import json


def cmd_strategy(args):
    """策略管理命令入口"""
    if args.strategy_action == "list":
        _list_strategies(args)
    elif args.strategy_action == "status":
        _show_status(args)
    else:
        print("用法: agiquant strategy list|status")


def _list_strategies(args):
    """列出策略"""
    try:
        from src.core.strategy.plugin_loader import plugin_loader
        plugin_loader.load_plugins()
        plugins = plugin_loader.list_plugins()

        if not plugins:
            print("未找到策略插件")
            return

        status_filter = args.status if hasattr(args, 'status') else None

        print(f"\n{'ID':<35} {'名称':<25} {'版本'}")
        print("─" * 70)
        for p in plugins:
            if status_filter and p.get('status', '') != status_filter:
                continue
            print(f"  {p['id']:<33} {p['name']:<25} {p.get('version', '1.0')}")
        print(f"\n共 {len(plugins)} 个策略\n")
    except Exception as e:
        print(f"加载策略失败: {e}")


def _show_status(args):
    """查看策略状态"""
    sid = args.strategy_id
    try:
        from src.core.strategy.plugin_loader import plugin_loader
        plugin_loader.load_plugins()
        cls = plugin_loader.get_strategy_class(sid)
        if cls:
            print(f"\n策略: {cls.STRATEGY_NAME}")
            print(f"  ID: {cls.STRATEGY_ID}")
            print(f"  版本: {cls.STRATEGY_VERSION}")
            print(f"  作者: {cls.STRATEGY_AUTHOR}")
        else:
            print(f"未找到策略: {sid}")
    except Exception as e:
        print(f"查询失败: {e}")
