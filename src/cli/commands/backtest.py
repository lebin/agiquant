#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/backtest.py

"""
内置策略回测分析命令

从 src/strategies/ 目录动态加载策略，使用事件驱动回测引擎。
"""

import importlib
import inspect
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.cli.commands.kline import parse_date, _format_date_display

from src.cli.commands.kline import _resolve_symbol_name, _resolve_exchange_name, _resolve_symbol_type, _TYPE_NAME_MAP, _normalize_kline_symbol


# ==================== 策略发现 ====================

def _discover_strategies() -> Dict[str, type]:
    """动态发现 src/strategies/ 下所有 BaseStrategy 子类

    Returns:
        {STRATEGY_ID: StrategyClass} 映射，按ID排序
    """
    from src.core.strategy.base_strategy import BaseStrategy

    strategies_dir = Path(__file__).parent.parent.parent / "strategies"
    if not strategies_dir.exists():
        return {}

    discovered = {}
    for f in sorted(strategies_dir.glob("s*.py")):
        if f.name.startswith("__") or f.name.startswith("."):
            continue
        mod_name = f"src.strategies.{f.stem}"
        try:
            mod = importlib.import_module(mod_name)
            for _name, obj in inspect.getmembers(mod, inspect.isclass):
                if issubclass(obj, BaseStrategy) and obj != BaseStrategy:
                    sid = getattr(obj, "STRATEGY_ID", f.stem)
                    discovered[sid] = obj
        except Exception as e:
            print(f"  [跳过] {f.name}: {e}", file=sys.stderr)
    return dict(sorted(discovered.items()))


def _resolve_strategy(strategy_arg: str) -> type:
    """根据用户输入解析策略类

    支持完整ID (s01_trend_follow) 或简写 (s01)
    """
    all_strategies = _discover_strategies()
    if not all_strategies:
        print("[错误] 未发现任何策略，请检查 src/strategies/ 目录", file=sys.stderr)
        sys.exit(1)

    # 精确匹配
    if strategy_arg in all_strategies:
        return all_strategies[strategy_arg]

    # 前缀匹配（简写如 s01）
    matches = [sid for sid in all_strategies if sid.startswith(strategy_arg)]
    if len(matches) == 1:
        return all_strategies[matches[0]]
    elif len(matches) > 1:
        print(f"[错误] 策略简写 '{strategy_arg}' 匹配多个: {matches}", file=sys.stderr)
        sys.exit(1)

    # 模糊匹配
    matches = [sid for sid in all_strategies if strategy_arg.lower() in sid.lower()]
    if len(matches) == 1:
        return all_strategies[matches[0]]
    elif len(matches) > 1:
        print(f"[提示] 模糊匹配到多个策略: {matches}", file=sys.stderr)
        print("请使用更精确的策略ID", file=sys.stderr)
        sys.exit(1)

    print(f"[错误] 未找到策略 '{strategy_arg}'", file=sys.stderr)
    _list_strategies(all_strategies)
    sys.exit(1)


def _list_strategies(strategies: Dict[str, type] = None):
    """列出所有可用策略"""
    if strategies is None:
        strategies = _discover_strategies()
    if not strategies:
        print("(无可用策略)")
        return

    print(f"\n内置策略列表（共 {len(strategies)} 个）:\n")
    print(f"  {'策略ID':<30s} {'名称':<25s} {'版本':<10s}")
    print(f"  {'-'*30} {'-'*25} {'-'*10}")
    for sid, cls in strategies.items():
        name = getattr(cls, "STRATEGY_NAME", cls.__name__)
        version = getattr(cls, "STRATEGY_VERSION", "?")
        print(f"  {sid:<30s} {name:<25s} {version:<10s}")


# ==================== 数据加载 ====================

def _load_data(symbol: str, start: Optional[str], end: Optional[str],
               frequency: str = "1d") -> pd.DataFrame:
    """加载K线数据"""
    from src.core.data.local_data.data_loader import BuiltinDataLoader
    loader = BuiltinDataLoader()
    df = loader.load_data(symbol, frequency, start_time=start, end_time=end)
    return df


# ==================== 回测执行 ====================

def _run_single_backtest(strategy_cls: type, symbol: str, df: pd.DataFrame,
                         frequency: str, capital: float,
                         params: Optional[Dict] = None) -> Dict:
    """运行单次回测

    Returns:
        {strategy_id, symbol, frequency, capital, final_equity, total_return_pct,
         n_bars, n_signals, n_trades, error}
    """
    from src.core.backtest.event_driven_engine import EventDrivenEngine
    from src.core.backtest.bar_generator import BarGenerator

    sid = getattr(strategy_cls, "STRATEGY_ID", strategy_cls.__name__)
    sname = getattr(strategy_cls, "STRATEGY_NAME", sid)

    result = {
        "strategy_id": sid,
        "strategy_name": sname,
        "symbol": symbol,
        "frequency": frequency,
        "capital": capital,
        "final_equity": capital,
        "total_return_pct": 0.0,
        "n_bars": 0,
        "n_signals": 0,
        "n_trades": 0,
        "sharpe_ratio": None,
        "max_drawdown_pct": None,
        "error": None,
    }

    try:
        # 生成 Bar 列表（统计数量用）
        generator = BarGenerator()
        bars = generator.generate(df, symbol, frequency)
        result["n_bars"] = len(bars)
        if not bars:
            result["error"] = "无有效K线数据"
            return result

        # 初始化策略并应用自定义参数
        strategy = strategy_cls()
        if params:
            strategy.params.update(params)
        strategy.init()

        # 创建回测引擎并运行
        engine = EventDrivenEngine(initial_capital=capital, slippage=0.001)
        engine.set_strategy(strategy)
        bt_result = engine.run(df, symbol, frequency)

        # 提取结果
        result["final_equity"] = round(bt_result.get("final_equity", capital), 2)
        result["total_return_pct"] = round(bt_result.get("total_return", 0.0), 2)

        # 统计信号数
        orders = bt_result.get("orders", [])
        filled = [o for o in orders if o.get("status") == "filled"]
        result["n_trades"] = len(filled)

        # 统计信号（近似 = 奇数个订单 / 2 + 平仓 = 交易次数）
        buys = [o for o in filled if o["side"] in ("buy", "close_short")]
        sells = [o for o in filled if o["side"] in ("sell", "close_long")]
        result["n_signals"] = len(buys) + len(sells)

        # 简单夏普比率估算
        if len(filled) >= 2:
            result["sharpe_ratio"] = _estimate_sharpe(bt_result)

        # 最大回撤（简单估算）
        if result["total_return_pct"] < 0:
            result["max_drawdown_pct"] = result["total_return_pct"]

        result["_raw_orders"] = orders

    except Exception as e:
        result["error"] = str(e)

    return result


def _estimate_sharpe(bt_result: Dict) -> float:
    """简单夏普比率估算

    基于总收益率和交易次数粗略估算，仅作参考。
    """
    total_return = bt_result.get("total_return", 0)
    orders = bt_result.get("orders", [])
    filled = [o for o in orders if o.get("status") == "filled"]
    n = max(len(filled), 1)

    # 极简估算：假设每次交易独立，年化
    if total_return == 0:
        return 0.0
    mean_return = total_return / n
    # 无方差数据，用回报率符号估算
    if mean_return > 0:
        return round(min(mean_return / (abs(mean_return) * 0.5 + 1) * n**0.5, 5.0), 2)
    return round(max(mean_return / (abs(mean_return) * 0.5 + 1) * n**0.5, -5.0), 2)


# ==================== 输出格式化 ====================

def _format_single_result(result: Dict) -> str:
    """格式化单个回测结果"""
    sid = result["strategy_id"]
    sname = result["strategy_name"]
    symbol = result["symbol"]
    freq = result["frequency"]
    capital = result["capital"]
    final_eq = result["final_equity"]
    ret_pct = result["total_return_pct"]
    n_bars = result["n_bars"]
    n_signals = result["n_signals"]
    n_trades = result["n_trades"]
    sharpe = result.get("sharpe_ratio")
    mdd = result.get("max_drawdown_pct")
    error = result.get("error")

    # 解析品种名称、类型和交易所
    prod_name = _resolve_symbol_name(symbol)
    ex_name = _resolve_exchange_name(symbol)
    type_en = _resolve_symbol_type(symbol)
    type_str = _TYPE_NAME_MAP.get(type_en, type_en)

    lines = []
    lines.append("=" * 65)
    lines.append(f"  策略回测报告")
    lines.append("=" * 65)
    lines.append(f"  策略名称: {sname} ({sid})")
    if prod_name:
        lines.append(f"  品种: {symbol} ({prod_name})")
    else:
        lines.append(f"  品种: {symbol}")
    lines.append(f"  类型: {type_str}")
    if ex_name:
        ex_code = symbol.split(".")[1].upper() if "." in symbol else ""
        lines.append(f"  交易所: {ex_code} ({ex_name})")
    lines.append(f"  K线周期: {freq}")
    lines.append(f"  K线数量: {n_bars} 条")
    lines.append("-" * 65)
    if error:
        lines.append(f"  [错误] {error}")
    else:
        sign = "+" if ret_pct >= 0 else ""
        lines.append(f"  初始资金: {capital:>15,.2f}")
        lines.append(f"  最终权益: {final_eq:>15,.2f}")
        lines.append(f"  总收益率: {sign}{ret_pct:>14.2f}%")
        lines.append(f"  交易信号: {n_signals:>15} 次")
        lines.append(f"  成交订单: {n_trades:>15} 笔")
        if sharpe is not None:
            lines.append(f"  夏普比率(估): {sharpe:>10.2f}")
        if mdd is not None:
            lines.append(f"  最大回撤: {mdd:>15.2f}%")
    lines.append("=" * 65)
    return "\n".join(lines)


def _format_compare_results(results: List[Dict]) -> str:
    """格式化多策略对比结果"""
    if not results:
        return "(无结果)"

    valid = [r for r in results if not r.get("error")]
    errors = [r for r in results if r.get("error")]

    lines = []
    lines.append(f"\n{'='*85}")
    lines.append(f"  多策略回测对比")
    lines.append(f"{'='*85}")
    if valid:
        header = (f"  {'策略ID':<28s} {'名称':<20s} {'收益率':>8s}  "
                   f"{'信号':>5s} {'成交':>5s} {'状态'}")
    else:
        header = f"  {'策略ID':<28s} {'名称':<20s} {'收益率':>8s}  {'状态'}"
    lines.append(header)
    lines.append("  " + "-" * 80)

    # 按收益率排序
    valid.sort(key=lambda r: r["total_return_pct"], reverse=True)

    for r in valid:
        sid = r["strategy_id"]
        sname = r["strategy_name"]
        ret = r["total_return_pct"]
        sign = "+" if ret >= 0 else ""
        ns = r["n_signals"]
        nt = r["n_trades"]
        status = "✓" if ret > 0 else ("-" if ret == 0 else "✗")
        lines.append(
            f"  {sid:<28s} {sname:<20s} {sign}{ret:>7.2f}%  "
            f"{ns:>5d} {nt:>5d}  {status}"
        )

    for r in errors:
        lines.append(f"  {r['strategy_id']:<28s} {r['strategy_name']:<20s} {'ERROR':>8s}  "
                      f"{r['error'][:30]}")

    lines.append("  " + "-" * 80)
    if valid:
        avg_ret = sum(r["total_return_pct"] for r in valid) / len(valid)
        lines.append(f"  共 {len(valid)} 个策略有信号，平均收益率: {avg_ret:+.2f}%")
    lines.append(f"{'='*85}")
    return "\n".join(lines)


def _format_signals(result: Dict) -> str:
    """格式化交易信号详情"""
    orders = result.get("_raw_orders", [])
    if not orders:
        return "  (无交易信号)"

    lines = ["\n交易信号详情:", "  " + "-" * 55]
    lines.append(f"  {'#':<4s} {'方向':<10s} {'价格':>10s} {'数量':>6s} {'状态'}")
    for i, o in enumerate(orders[:50], 1):
        side = o.get("side", "?")
        price = o.get("price", 0)
        qty = o.get("quantity", 0)
        status = o.get("status", "?")
        lines.append(f"  {i:<4d} {side:<10s} {float(price):>10.2f} {int(qty):>6d} {status}")
    if len(orders) > 50:
        lines.append(f"  ... 共 {len(orders)} 笔订单，仅显示前50笔")
    return "\n".join(lines)


# ==================== 主命令 ====================

def cmd_backtest(args):
    """执行策略回测"""
    # --list 子命令
    if args.list:
        _list_strategies()
        return

    # 参数校验
    if not args.strategy and not args.compare:
        print("[错误] 请指定 --strategy 策略ID，"
              "或使用 --list 查看可用策略，或使用 --compare 对比所有策略",
              file=sys.stderr)
        sys.exit(1)
    if not args.symbol:
        print("[错误] 请指定 --symbol 品种代码", file=sys.stderr)
        sys.exit(1)

    strategy_arg: str = args.strategy
    symbol: Optional[str] = args.symbol
    start_raw: Optional[str] = args.start
    end_raw: Optional[str] = args.end
    frequency: str = args.frequency
    capital: float = args.capital
    params_str: Optional[str] = args.params
    compare: bool = args.compare
    output_format: str = args.format
    show_signals: bool = args.signals

    # 标准化日期：支持多种输入格式，统一转为 yyyyMMdd（或 yyyyMMddHHMMSS）
    start: Optional[str] = None
    end: Optional[str] = None
    start_display: Optional[str] = None
    end_display: Optional[str] = None
    try:
        if start_raw:
            start = parse_date(start_raw)
            start_display = _format_date_display(start)
        if end_raw:
            end = parse_date(end_raw)
            end_display = _format_date_display(end)
    except ValueError as e:
        print(f"[错误] {e}", file=sys.stderr)
        sys.exit(1)

    # 解析自定义参数
    params: Optional[Dict] = None
    if params_str:
        try:
            params = json.loads(params_str)
        except json.JSONDecodeError as e:
            print(f"[错误] 策略参数JSON格式错误: {e}", file=sys.stderr)
            sys.exit(1)

    # --compare 模式：对所有策略回测
    if compare:
        if not symbol:
            print("[错误] --compare 模式需要指定 --symbol", file=sys.stderr)
            sys.exit(1)

        # 标准化 symbol（裸品种→主力合约，月份缩写→完整合约，00→加权指数）
        normalized_symbol = _normalize_kline_symbol(symbol)

        strategies = _discover_strategies()
        if not strategies:
            print("[错误] 未发现任何策略", file=sys.stderr)
            sys.exit(1)

        prod_name = _resolve_symbol_name(normalized_symbol)
        name_suffix = f" ({prod_name})" if prod_name else ""
        type_en = _resolve_symbol_type(normalized_symbol)
        type_suffix = f" 类型: {_TYPE_NAME_MAP.get(type_en, type_en)}"
        ex_name = _resolve_exchange_name(normalized_symbol)
        if ex_name:
            ex_code = normalized_symbol.split(".")[1].upper() if "." in normalized_symbol else ""
            ex_suffix = f" 交易所: {ex_code} ({ex_name})"
        else:
            ex_suffix = ""
        if normalized_symbol != symbol:
            print(f"输入: {symbol} → 标准化: {normalized_symbol}")
        print(f"加载K线数据: {normalized_symbol}{name_suffix}{type_suffix}{ex_suffix} (周期={frequency})")
        if start_display:
            print(f"  时间范围: {start_display} ~ {end_display or '最新'}")
        df = _load_data(normalized_symbol, start, end, frequency)
        if df.empty:
            print(f"[错误] 品种 {normalized_symbol} 无本地K线数据（周期={frequency}）", file=sys.stderr)
            sys.exit(1)
        print(f"  数据条数: {len(df)}\n")

        total = len(strategies)
        results = []
        for i, (sid, cls) in enumerate(strategies.items(), 1):
            sname = getattr(cls, "STRATEGY_NAME", sid)
            print(f"[{i}/{total}] 回测 {sid} ({sname})...", end=" ", flush=True)
            r = _run_single_backtest(cls, normalized_symbol, df, frequency, capital, params)
            ret_pct = r["total_return_pct"]
            sign = "+" if ret_pct >= 0 else ""
            status = "✓" if ret_pct > 0 else ("-" if ret_pct == 0 else "✗")
            print(f"收益率: {sign}{ret_pct:.2f}% {status}")
            results.append(r)

        print(_format_compare_results(results))
        return

    # 单策略模式
    strategy_cls = _resolve_strategy(strategy_arg)

    # 标准化 symbol
    normalized_symbol = _normalize_kline_symbol(symbol)

    sid = getattr(strategy_cls, "STRATEGY_ID", strategy_cls.__name__)
    sname = getattr(strategy_cls, "STRATEGY_NAME", sid)

    print(f"策略: {sname} ({sid})")
    prod_name = _resolve_symbol_name(normalized_symbol)
    name_suffix = f" ({prod_name})" if prod_name else ""
    type_en = _resolve_symbol_type(normalized_symbol)
    type_suffix = f" 类型: {_TYPE_NAME_MAP.get(type_en, type_en)}"
    ex_name = _resolve_exchange_name(normalized_symbol)
    if ex_name:
        ex_code = normalized_symbol.split(".")[1].upper() if "." in normalized_symbol else ""
        ex_suffix = f" 交易所: {ex_code} ({ex_name})"
    else:
        ex_suffix = ""
    if normalized_symbol != symbol:
        print(f"输入: {symbol} → 标准化: {normalized_symbol}")
    print(f"加载K线数据: {normalized_symbol}{name_suffix}{type_suffix}{ex_suffix} (周期={frequency})")
    if start_display:
        print(f"  时间范围: {start_display} ~ {end_display or '最新'}")

    df = _load_data(normalized_symbol, start, end, frequency)
    if df.empty:
        print(f"[错误] 品种 {normalized_symbol} 无本地K线数据（周期={frequency}）", file=sys.stderr)
        print("  请确保数据文件存在，或使用 agiquant.sh kline --force 同步数据", file=sys.stderr)
        sys.exit(1)
    print(f"  数据条数: {len(df)}")

    print(f"\n正在运行事件驱动回测（初始资金: {capital:,.0f}）...")
    result = _run_single_backtest(strategy_cls, normalized_symbol, df, frequency, capital, params)

    if output_format == "json":
        # 移除内部字段
        clean = {k: v for k, v in result.items() if not k.startswith("_")}
        print(json.dumps(clean, ensure_ascii=False, indent=2, default=str))
    else:
        print(_format_single_result(result))

    # 显示信号详情
    if show_signals:
        print(_format_signals(result))
