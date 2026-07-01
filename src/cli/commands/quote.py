#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/quote.py

"""
实时行情查询命令

通过行情网关（MarketDataGateway）获取实时行情，
指数走搜狐缓存，非指数走统一网关。
"""

import json
import sys
from typing import List

from src.core.market_service import (
    _TYPE_NAME_MAP,
    normalize_kline_symbol,
    resolve_symbol_name,
    resolve_symbol_type,
    resolve_exchange_name,
    get_realtime_quotes,
    to_quote_symbol,
)


# 期货交易所集合
_FUTURES_EXCHANGES = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}


def _format_quotes_table(quotes: list, symbols: List[str]) -> str:
    """格式化为表格，使用 SymbolRegistry 解析品种名称确保准确性"""
    if not quotes:
        return "(无数据)"

    def _format_price(val, symbol: str = "") -> str:
        if val is None:
            return "-"
        fval = float(val)
        if fval == 0:
            return "-"
        if symbol and "." in symbol:
            ex = symbol.split(".")[-1].upper()
            if ex in _FUTURES_EXCHANGES:
                return f"{fval:.3f}".rstrip("0").rstrip(".")
        return f"{fval:.2f}"

    def _format_int(val) -> str:
        if val is None:
            return "-"
        return f"{int(float(val)):,}"

    rows = []
    for i, q in enumerate(quotes):
        d = q.to_dict() if hasattr(q, "to_dict") else q

        symbol = symbols[i] if i < len(symbols) else d.get("sec_code", "?")
        code = d.get("sec_code", symbol)
        resolved_name = resolve_symbol_name(symbol) or resolve_symbol_name(code)
        api_name = d.get("name", "")
        name = resolved_name or api_name or code

        ex_name = resolve_exchange_name(symbol)
        ex_str = ex_name or "-"
        type_en = resolve_symbol_type(symbol)
        type_str = _TYPE_NAME_MAP.get(type_en, type_en) if type_en else "-"

        raw_date = d.get("date", "")
        if raw_date and "T" in str(raw_date):
            try:
                dt_part, tm_part = str(raw_date).split("T")
                tm_part = tm_part.split(".")[0]
                quote_time = f"{dt_part} {tm_part}"
            except Exception:
                quote_time = str(raw_date)
        else:
            quote_time = str(raw_date) if raw_date else "-"

        price = d.get("last_price", d.get("price", d.get("latest_price", 0)))
        open_p = d.get("open", 0)
        high = d.get("highest", d.get("high", 0))
        low = d.get("lowest", d.get("low", 0))
        pre_close = d.get("pre_close", d.get("prev_close", price))
        volume = d.get("turnover_volume", d.get("volume", 0))
        open_interest = d.get("holding_volume", d.get("open_interest", 0))
        change_pct = 0.0
        if pre_close and float(pre_close) != 0:
            change_pct = (float(price) - float(pre_close)) / float(pre_close) * 100

        rows.append({
            "行情时间": quote_time,
            "代码": code,
            "名称": name,
            "类型": type_str,
            "交易所": ex_str,
            "最新价": _format_price(price, symbol),
            "涨跌幅": f"{change_pct:+.2f}%" if change_pct else "-",
            "开盘": _format_price(open_p, symbol),
            "最高": _format_price(high, symbol),
            "最低": _format_price(low, symbol),
            "昨收": _format_price(pre_close, symbol),
            "成交量": _format_int(volume),
            "持仓": _format_int(open_interest),
        })

    if not rows:
        return "(数据解析失败)"

    cols = list(rows[0].keys())
    col_widths = {}
    for col in cols:
        col_widths[col] = max(len(col), max(len(str(r[col])) for r in rows))

    header = "  ".join(col.ljust(col_widths[col]) for col in cols)
    sep = "  ".join("-" * col_widths[col] for col in cols)
    body = "\n".join(
        "  ".join(str(r[col]).ljust(col_widths[col]) for col in cols)
        for r in rows
    )
    return f"{header}\n{sep}\n{body}"


def cmd_quote(args):
    """执行实时行情查询（自动标准化品种代码）"""
    symbols_str: str = args.symbols
    output_format: str = args.format

    raw_symbols = [s.strip() for s in symbols_str.split(",") if s.strip()]
    if not raw_symbols:
        print("[错误] 未提供有效品种代码", file=sys.stderr)
        sys.exit(1)

    # 标准化品种代码
    kline_symbols = []
    for s in raw_symbols:
        normalized = normalize_kline_symbol(s)
        kline_symbols.append(normalized)

    # 转为行情 API 兼容格式
    symbols = [to_quote_symbol(s) for s in kline_symbols]

    # 显示标准化映射
    print(f"查询 {len(symbols)} 个品种实时行情...", end="")
    if any(n != r for n, r in zip(kline_symbols, raw_symbols)):
        mapped = ", ".join(f"{r}→{n}" for r, n in zip(raw_symbols, kline_symbols) if r != n)
        print(f"  ({mapped})")
    else:
        print()

    try:
        quotes = get_realtime_quotes(symbols)
    except Exception as e:
        print(f"[错误] 行情查询失败: {e}", file=sys.stderr)
        sys.exit(1)

    if not quotes:
        print("[提示] 未获取到行情数据，请检查网络连接或品种代码是否正确")
        print("  支持的品种格式: AU2506.SHFE, rb2510.SHFE, 000001.SZ, 600000.SH")
        sys.exit(0)

    if output_format == "json":
        result = []
        for q in quotes:
            if hasattr(q, "to_dict"):
                d = q.to_dict()
                for k, v in d.items():
                    if hasattr(v, "isoformat"):
                        d[k] = v.isoformat()
                    elif hasattr(v, "__float__"):
                        d[k] = float(v)
                result.append(d)
            else:
                result.append(q)
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    else:
        print(_format_quotes_table(quotes, kline_symbols))
