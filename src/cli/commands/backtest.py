#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/backtest.py

"""
CLI 命令: V9.5 策略回测

用法:
  agiquant backtest --list
  agiquant backtest --strategy s_v95_long_rule1_support --symbol rb2501 --start 2025-01-01 --end 2025-12-31
  agiquant backtest --strategy s_v95_long_rule2_trend --symbol jm2509 --capital 500000

设计原则:
- 使用 EventDrivenEngine + TradePipeline 风控全链路
- 支持所有 V9.5 策略（做多7规则+做空4规则+辅助）
- 期货品种自动使用主力合约数据
- 结果输出支持 table/json 两种格式
"""

import json
from datetime import datetime


RED = '\033[0;31m'
GREEN = '\033[0;32m'
YELLOW = '\033[1;33m'
BLUE = '\033[0;34m'
CYAN = '\033[0;36m'
BOLD = '\033[1m'
NC = '\033[0m'


def info(msg):
    print(f"{BLUE}ℹ{NC} {msg}")


def success(msg):
    print(f"{GREEN}✓{NC} {msg}")


def warn(msg):
    print(f"{YELLOW}⚠{NC} {msg}")


def error(msg):
    print(f"{RED}✗{NC} {msg}")


def header(msg):
    print(f"\n{CYAN}{BOLD}━━━ {msg} ━━━{NC}\n")


def cmd_backtest(args):
    """回测命令入口"""
    if args.list:
        _list_strategies()
        return

    # 参数验证
    if not args.strategy:
        error("请指定策略ID: --strategy <STRATEGY_ID>")
        print("  使用 --list 查看所有可用策略")
        return
    if not args.symbol:
        error("请指定品种代码: --symbol <CODE>")
        return
    if not args.start or not args.end:
        error("请指定回测日期范围: --start YYYY-MM-DD --end YYYY-MM-DD")
        return

    # 解析策略参数
    params = {}
    if args.params:
        try:
            params = json.loads(args.params)
        except json.JSONDecodeError:
            error(f"策略参数JSON格式错误: {args.params}")
            return

    # 执行回测
    _run_backtest(
        strategy_id=args.strategy,
        symbol=args.symbol,
        start_date=args.start,
        end_date=args.end,
        initial_capital=args.capital,
        params=params,
        output_format=args.format,
    )


def _list_strategies():
    """列出所有可用V9.5策略"""
    header("可用 V9.5 策略")

    try:
        from src.core.backtest.v95_strategy_loader import list_strategies
        strategies = list_strategies()
    except ImportError as e:
        error(f"加载策略失败: {e}")
        return

    if not strategies:
        warn("未找到任何V9.5策略")
        return

    # 按类别分组
    long_rules = []
    short_rules = []
    aux_rules = []

    for s in strategies:
        sid = s["id"]
        if "long" in sid:
            long_rules.append(s)
        elif "short" in sid:
            short_rules.append(s)
        else:
            aux_rules.append(s)

    print(f"{'ID':<40} {'名称'}")
    print("─" * 70)

    if long_rules:
        print(f"\n{GREEN}做多规则:{NC}")
        for s in sorted(long_rules, key=lambda x: x["id"]):
            print(f"  {s['id']:<38} {s['name']}")

    if short_rules:
        print(f"\n{RED}做空规则:{NC}")
        for s in sorted(short_rules, key=lambda x: x["id"]):
            print(f"  {s['id']:<38} {s['name']}")

    if aux_rules:
        print(f"\n{BLUE}辅助策略:{NC}")
        for s in sorted(aux_rules, key=lambda x: x["id"]):
            print(f"  {s['id']:<38} {s['name']}")

    print()


def _run_backtest(strategy_id, symbol, start_date, end_date,
                  initial_capital, params, output_format):
    """执行V9.5策略回测"""
    header(f"V9.5 策略回测")

    info(f"策略: {strategy_id}")
    info(f"品种: {symbol}")
    info(f"日期: {start_date} ~ {end_date}")
    info(f"资金: {initial_capital:,.0f}")
    if params:
        info(f"参数: {json.dumps(params, ensure_ascii=False)}")
    print()

    # 1. 加载V9.5策略
    info("加载V9.5策略...")
    try:
        from src.core.backtest.v95_strategy_loader import load_strategy
        strategy = load_strategy(strategy_id, params)
        if not strategy:
            error(f"未找到策略: {strategy_id}")
            print("  使用 --list 查看所有可用策略")
            return
        success(f"策略已加载: {strategy.STRATEGY_NAME}")
    except Exception as e:
        error(f"策略加载失败: {e}")
        return

    # 2. 加载K线数据
    info("加载K线数据...")
    try:
        from src.core.data.data_source_factory import data_source_factory
        from src.core.backtest.data_loader import BacktestDataLoader

        loader = BacktestDataLoader(data_source_factory)
        df = loader.load_data(symbol, start_date, end_date)

        if df is None or df.empty:
            # 尝试使用主力合约代码
            info("尝试使用主力合约代码...")
            main_symbol = _resolve_main_contract(symbol, start_date)
            if main_symbol and main_symbol != symbol:
                info(f"主力合约: {main_symbol}")
                df = loader.load_data(main_symbol, start_date, end_date)
                if df is not None and not df.empty:
                    symbol = main_symbol

        if df is None or df.empty:
            # 使用模拟数据
            warn("本地数据为空，使用模拟数据进行演示")
            df = _generate_mock_data(start_date, end_date)
        else:
            success(f"数据已加载: {len(df)} 条K线")
    except Exception as e:
        warn(f"数据加载失败: {e}，使用模拟数据")
        df = _generate_mock_data(start_date, end_date)

    # 3. 创建回测引擎
    info("初始化回测引擎...")
    try:
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        from src.core.strategy.trade_pipeline import TradePipeline
        from src.core.strategy.plan_manager import InMemoryPlanManager
        from src.core.strategy.signal_router import SignalRouter, ExecutionMode

        pm = InMemoryPlanManager()
        plan = pm.create_plan("cli_user", f"CLI回测-{strategy_id}",
                              initial_capital, strategy_ids=[strategy_id])
        router = SignalRouter(ExecutionMode.BACKTEST, pm)
        pipeline = TradePipeline()

        engine = EventDrivenEngine(
            initial_capital=initial_capital,
            slippage=0.001,
            pipeline=pipeline,
        )
        engine.set_strategy(strategy)
        success("回测引擎就绪")
    except Exception as e:
        error(f"引擎初始化失败: {e}")
        return

    # 4. 执行回测
    info("执行回测...")
    print()
    try:
        result = engine.run(df, symbol, '1d')
    except Exception as e:
        error(f"回测执行失败: {e}")
        return

    # 5. 输出结果
    print()
    if output_format == "json":
        _print_result_json(result)
    else:
        _print_result_table(result, strategy_id, symbol, start_date, end_date)


def _resolve_main_contract(symbol, trade_date_str):
    """解析主力合约代码"""
    try:
        from src.core.data.local_data.main_future import (
            get_product_code, _guess_exchange, get_last_main_future_contract
        )

        product = get_product_code(symbol)
        exchange = _guess_exchange(symbol)

        if not exchange:
            return None

        main_code = get_last_main_future_contract(exchange, product)
        return main_code
    except Exception:
        return None


def _generate_mock_data(start_date, end_date):
    """生成模拟K线数据"""
    import pandas as pd
    import numpy as np

    dates = pd.date_range(start=start_date, end=end_date, freq='B')
    if len(dates) == 0:
        return pd.DataFrame()

    np.random.seed(42)
    close_prices = 3500 * (1 + np.random.randn(len(dates)).cumsum() * 0.01)

    df = pd.DataFrame({
        'open': close_prices * (1 + np.random.randn(len(dates)) * 0.002),
        'high': close_prices * (1 + np.abs(np.random.randn(len(dates)) * 0.005)),
        'low': close_prices * (1 - np.abs(np.random.randn(len(dates)) * 0.005)),
        'close': close_prices,
        'volume': np.random.randint(1000, 100000, len(dates))
    }, index=dates)

    return df


def _print_result_table(result, strategy_id, symbol, start_date, end_date):
    """以表格格式输出回测结果"""
    header("回测结果")

    total_return = result.get('total_return', 0)
    final_equity = result.get('final_equity', 0)
    initial_capital = result.get('initial_capital', 100000)

    # 计算年化收益率
    days = max((datetime.strptime(end_date, '%Y-%m-%d') -
                datetime.strptime(start_date, '%Y-%m-%d')).days, 1)
    total_return_decimal = total_return / 100
    annualized = ((1 + total_return_decimal) ** (365 / days) - 1) * 100 if total_return_decimal > -1 else total_return

    orders = result.get('orders', [])
    buy_count = len([o for o in orders if o.get('side') == 'buy'])
    sell_count = len([o for o in orders if o.get('side') == 'sell'])
    total_trades = min(buy_count, sell_count)

    # 盈亏统计
    pnl_list = result.get('pipeline_stats', {}).get('trade_results', [])
    win_count = len([p for p in pnl_list if p > 0]) if pnl_list else 0
    win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0

    print(f"  {'指标':<20} {'数值'}")
    print(f"  {'─' * 50}")
    print(f"  {'策略':<20} {strategy_id}")
    print(f"  {'品种':<20} {symbol}")
    print(f"  {'回测区间':<20} {start_date} ~ {end_date}")
    print(f"  {'初始资金':<20} {initial_capital:>15,.2f}")
    print(f"  {'最终权益':<20} {final_equity:>15,.2f}")

    color = GREEN if total_return >= 0 else RED
    print(f"  {'总收益率':<20} {color}{total_return:>14.2f}%{NC}")
    print(f"  {'年化收益率':<20} {color}{annualized:>14.2f}%{NC}")
    print(f"  {'总交易次数':<20} {total_trades:>15}")
    print(f"  {'买入次数':<20} {buy_count:>15}")
    print(f"  {'卖出次数':<20} {sell_count:>15}")
    print(f"  {'胜率':<20} {win_rate:>14.1f}%")

    # 风控统计
    pipeline_stats = result.get('pipeline_stats', {})
    if pipeline_stats:
        print(f"\n  {'风控统计':<20}")
        print(f"  {'─' * 50}")
        for key, value in pipeline_stats.items():
            if key != 'trade_results':
                print(f"  {key:<20} {value}")

    print()


def _print_result_json(result):
    """以JSON格式输出回测结果"""
    # 清理不可序列化的对象
    clean_result = {}
    for k, v in result.items():
        if k == 'pipeline_stats':
            clean_result[k] = {sk: sv for sk, sv in v.items()
                               if sk != 'trade_results'}
        else:
            clean_result[k] = v

    print(json.dumps(clean_result, ensure_ascii=False, indent=2, default=str))
