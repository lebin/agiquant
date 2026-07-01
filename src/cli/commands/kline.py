#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/kline.py

"""
K线历史数据查询命令

日线数据从本地 CSV 加载，其他频率通过外部接口（akshare/tqsdk）获取。
支持单个品种和批量品种查询。
"""

import json
import sys
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd

from src.core.market_service import (
    _TYPE_NAME_MAP,
    _normalize_close_time,
    get_intraday_data,
    get_kline_batch,
    get_kline_data,
    normalize_kline_symbol,
    parse_date,
    resolve_exchange_name,
    resolve_symbol_name,
    resolve_symbol_type,
)


def _format_date_display(date_str: str) -> str:
    """标准化日期 → 人类可读格式"""
    try:
        if len(date_str) == 8:
            dt = datetime.strptime(date_str, "%Y%m%d")
            return dt.strftime("%Y-%m-%d")
        elif len(date_str) == 14:
            dt = datetime.strptime(date_str, "%Y%m%d%H%M%S")
            return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        pass
    return date_str


def _dt_format(frequency: str) -> str:
    """根据频率返回日期显示格式：日线及以上不显示时分秒"""
    freq = frequency.lower()
    # 日/周/月/季/年级别只显示日期
    if freq in ("1d", "1w", "1m", "1q", "1y", "d", "w", "m", "3m", "6m", "1M"):
        return "%Y-%m-%d"
    return "%Y-%m-%d %H:%M:%S"


def _format_table(df: pd.DataFrame, frequency: str,
                  limit: Optional[int] = None,
                  head_n: Optional[int] = None, tail_n: Optional[int] = None,
                  fields: Optional[str] = None) -> str:
    """格式化DataFrame为表格字符串"""
    if df.empty:
        return "(无数据)"

    display_df = df.copy()
    if fields:
        wanted = [f.strip() for f in fields.split(",")]
        available = [f for f in wanted if f in display_df.columns]
        if available:
            display_df = display_df[available]

    if limit and limit > 0:
        display_df = display_df.tail(limit)
    if head_n and head_n > 0:
        display_df = display_df.head(head_n)
    if tail_n and tail_n > 0:
        display_df = display_df.tail(tail_n)

    date_fmt = _dt_format(frequency)

    index_name = display_df.index.name or "datetime"
    display_df = display_df.reset_index()
    if pd.api.types.is_datetime64_any_dtype(display_df[index_name]):
        display_df[index_name] = display_df[index_name].dt.strftime(date_fmt)

    _LARGE_NUM_COLS = {"amount", "volume", "open_interest", "holding_amount"}
    for col in display_df.columns:
        if col == index_name:
            continue
        if display_df[col].dtype in ("float64", "float32"):
            if col in _LARGE_NUM_COLS:
                display_df[col] = display_df[col].apply(
                    lambda x: f"{x:,.0f}" if pd.notna(x) else "-"
                )
            else:
                display_df[col] = display_df[col].apply(
                    lambda x: f"{x:.2f}" if pd.notna(x) else ""
                )
        elif display_df[col].dtype in ("int64", "int32"):
            display_df[col] = display_df[col].apply(
                lambda x: f"{x:,}" if pd.notna(x) else ""
            )
        elif pd.api.types.is_datetime64_any_dtype(display_df[col]):
            display_df[col] = display_df[col].dt.strftime(date_fmt)

    return display_df.to_string(index=False, max_rows=1000)


def _format_json(df: pd.DataFrame, frequency: str,
                 limit: Optional[int] = None,
                 head_n: Optional[int] = None, tail_n: Optional[int] = None,
                 fields: Optional[str] = None) -> str:
    """格式化为JSON"""
    if df.empty:
        return "[]"

    display_df = df.copy()
    if fields:
        wanted = [f.strip() for f in fields.split(",")]
        available = [f for f in wanted if f in display_df.columns]
        if available:
            display_df = display_df[available]
    if limit and limit > 0:
        display_df = display_df.tail(limit)
    if head_n and head_n > 0:
        display_df = display_df.head(head_n)
    if tail_n and tail_n > 0:
        display_df = display_df.tail(tail_n)

    date_fmt = _dt_format(frequency)

    if hasattr(display_df.index, "strftime"):
        display_df.index = display_df.index.strftime(date_fmt)
    for col in display_df.columns:
        if pd.api.types.is_datetime64_any_dtype(display_df[col]):
            display_df[col] = display_df[col].dt.strftime(date_fmt)

    records = display_df.reset_index().to_dict(orient="records")
    return json.dumps(records, ensure_ascii=False, indent=2, default=str)


def _format_csv(df: pd.DataFrame, frequency: str,
                limit: Optional[int] = None,
                head_n: Optional[int] = None, tail_n: Optional[int] = None,
                fields: Optional[str] = None) -> str:
    """格式化为CSV"""
    if df.empty:
        return ""

    display_df = df.copy()
    if fields:
        wanted = [f.strip() for f in fields.split(",")]
        available = [f for f in wanted if f in display_df.columns]
        if available:
            display_df = display_df[available]
    if limit and limit > 0:
        display_df = display_df.tail(limit)
    if head_n and head_n > 0:
        display_df = display_df.head(head_n)
    if tail_n and tail_n > 0:
        display_df = display_df.tail(tail_n)

    date_fmt = _dt_format(frequency)
    if hasattr(display_df.index, "strftime"):
        display_df.index = display_df.index.strftime(date_fmt)
    for col in display_df.columns:
        if pd.api.types.is_datetime64_any_dtype(display_df[col]):
            display_df[col] = display_df[col].dt.strftime(date_fmt)

    return display_df.to_csv()


def _print_symbol_header(symbol: str, df: pd.DataFrame, frequency: str,
                         original_symbol: Optional[str] = None):
    """打印品种信息头"""
    name = resolve_symbol_name(symbol)
    name_str = f" ({name})" if name else ""
    type_en = resolve_symbol_type(symbol)
    type_str = _TYPE_NAME_MAP.get(type_en, type_en) if type_en else ""
    type_str = f"  类型: {type_str}" if type_str else ""
    ex_code = symbol.split(".")[1].upper() if "." in symbol else ""
    ex_name = resolve_exchange_name(symbol)
    ex_str = f"  交易所: {ex_code} ({ex_name})" if ex_name else ""

    if original_symbol and original_symbol != symbol:
        print(f"输入: {original_symbol} → 标准化: {symbol}")
    print(f"品种: {symbol}{name_str}{type_str}{ex_str}  周期: {frequency}  "
          f"数据条数: {len(df)}")


def _get_default_fields(df: pd.DataFrame) -> str:
    """获取默认显示字段"""
    default_fields = ["open", "high", "low", "close", "volume", "amount"]
    for extra in ["open_interest", "turnover_rate"]:
        if extra in df.columns:
            default_fields.append(extra)
    return ",".join(default_fields)


def cmd_kline(args):
    """执行K线数据查询（支持单品种和批量品种）"""
    # ---- 解析参数 ----
    frequency: str = args.frequency
    start_raw: Optional[str] = getattr(args, "start", None)
    end_raw: Optional[str] = getattr(args, "end", None)
    limit: Optional[int] = getattr(args, "limit", None)
    output_format: str = getattr(args, "format", "table")
    head_n: Optional[int] = getattr(args, "head", None)
    tail_n: Optional[int] = getattr(args, "tail", None)
    fields: Optional[str] = getattr(args, "fields", None)

    # 解析日期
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

    # 如果既没有start/end也没有limit，默认显示最近20条
    if not start and not end and not limit:
        limit = 20

    # ---- 解析品种列表 ----
    raw_symbols: List[str] = []
    if hasattr(args, "symbols") and args.symbols:
        raw_symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    elif hasattr(args, "symbol") and args.symbol:
        raw_symbols = [args.symbol.strip()]

    if not raw_symbols:
        print("[错误] 未提供有效品种代码", file=sys.stderr)
        sys.exit(1)

    # 标准化品种代码
    normalized_map: Dict[str, str] = {}
    for s in raw_symbols:
        normalized = normalize_kline_symbol(s)
        normalized_map[s] = normalized

    # ---- 批量查询 ----
    normalized_list = list(normalized_map.values())
    results = get_kline_batch(normalized_list, frequency, start, end)

    # ---- 输出 ----
    is_batch = len(raw_symbols) > 1

    for raw_sym in raw_symbols:
        norm_sym = normalized_map[raw_sym]
        df = results.get(norm_sym, pd.DataFrame())

        if df.empty:
            print(f"[提示] 品种 {norm_sym} 无K线数据（周期={frequency}）")
            freq_lower = frequency.lower()
            if freq_lower in ("1d", "1w", "1m"):
                print("  本地数据路径: {DATA_ROOT}/code/d/{{exchange}}/{{sub_dir}}/{{code}}_{{freq}}.csv")
                print("  请确保数据文件存在，或使用外部分钟线查询")
            continue

        # 日线及以上周期：时间归一化
        df = _normalize_close_time(df, frequency)

        # 默认字段
        if not fields:
            fields = _get_default_fields(df)

        if is_batch or output_format == "json":
            # JSON 模式下使用批量格式（keyed by symbol）
            pass

        _print_symbol_header(norm_sym, df, frequency, raw_sym if raw_sym != norm_sym else None)
        if start_display or end_display:
            if start_display:
                print(f"起始: {start_display}", end="  ")
            if end_display:
                print(f"截止: {end_display}", end="")
            print()

        print("-" * 80)

        if output_format == "json":
            print(_format_json(df, frequency, limit, head_n, tail_n, fields))
        elif output_format == "csv":
            print(_format_csv(df, frequency, limit, head_n, tail_n, fields))
        else:
            print(_format_table(df, frequency, limit, head_n, tail_n, fields))

        if is_batch:
            print()  # 多品种之间空行分隔


def cmd_intraday(args):
    """执行分时图数据查询（通过 akshare stock_zh_a_minute 接口）

    本质上返回分钟级 OHLCV 数据，与 kline 命令不同之处在于
    直接使用 akshare 接口获取当日或近期分钟线，适合实时看盘。
    """
    symbol: str = args.symbol.strip()
    period: str = args.period
    output_format: str = getattr(args, "format", "table")
    limit: Optional[int] = getattr(args, "limit", None)

    normalized = normalize_kline_symbol(symbol)

    # 获取分时图数据（返回标准 OHLCV 格式，datetime 索引）
    df = get_intraday_data(normalized, period)

    if df.empty:
        print(f"[提示] 品种 {normalized} 无分时图数据（周期={period}分钟）")
        print("  分时图数据通过 akshare stock_zh_a_minute 接口获取")
        print("  支持股票/ETF 品种，期货暂不支持")
        sys.exit(0)

    # 默认字段
    fields = _get_default_fields(df)

    # 品种信息
    _print_symbol_header(normalized, df, f"{period}min")
    print("-" * 80)

    # 截取
    display_df = df.copy()
    if limit and limit > 0:
        display_df = display_df.tail(limit)

    # 格式化输出（使用标准 OHLCV 格式化器）
    if output_format == "json":
        print(_format_json(display_df, f"{period}min", limit, fields=fields))
    elif output_format == "csv":
        print(_format_csv(display_df, f"{period}min", limit, fields=fields))
    else:
        print(_format_table(display_df, f"{period}min", limit, fields=fields))
