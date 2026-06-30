#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/quote.py

"""
实时行情查询命令

通过新浪/腾讯等数据源获取实时行情。
"""

import json
import sys
from typing import List, Optional

from src.cli.commands.kline import _resolve_symbol_name, _resolve_exchange_name, _resolve_symbol_type, _TYPE_NAME_MAP


def _get_real_time_quotes(symbols: List[str]) -> list:
    """获取实时行情"""
    from src.core.data.market_data_gateway import MarketDataGateway

    gw = MarketDataGateway()
    try:
        quotes = gw.get_full_tick(symbols)
        return quotes if quotes else []
    except Exception as e:
        print(f"[警告] MarketDataGateway 查询失败: {e}", file=sys.stderr)
        # 降级：使用新浪/腾讯直接查询
        return _fallback_quotes(symbols)


def _fallback_quotes(symbols: List[str]) -> list:
    """降级方案：直接用新浪/腾讯工具查询"""
    futures = []
    stocks = []
    for s in symbols:
        if "." in s:
            code, ex = s.split(".")
            if ex.upper() in ("SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"):
                futures.append(s)
            elif ex.upper() in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
                stocks.append(s)
            else:
                stocks.append(s)

    results = []
    if futures:
        try:
            from src.core.data.sina_utils import get_futures_quote_str
            results.extend(get_futures_quote_str(",".join(futures)))
        except Exception as e:
            print(f"[警告] 新浪期货行情查询失败: {e}", file=sys.stderr)

    if stocks:
        try:
            from src.core.data.tencent_utils import get_stock_quote_str
            results.extend(get_stock_quote_str(",".join(stocks)))
        except Exception as e:
            print(f"[警告] 腾讯股票行情查询失败: {e}", file=sys.stderr)

    return results


def _format_quotes_table(quotes: list, symbols: List[str]) -> str:
    """格式化为表格，使用 SymbolRegistry 解析品种名称确保准确性"""
    if not quotes:
        return "(无数据)"

    rows = []
    for i, q in enumerate(quotes):
        d = q.to_dict() if hasattr(q, "to_dict") else q

        # 用 SymbolRegistry 解析规范名称，优于 API 返回的实时名称
        symbol = symbols[i] if i < len(symbols) else d.get("sec_code", "?")
        code = d.get("sec_code", symbol)
        resolved_name = _resolve_symbol_name(symbol) or _resolve_symbol_name(code)
        api_name = d.get("name", "")
        # 优先使用注册表名称，其次API名称，最后使用代码
        name = resolved_name or api_name or code

        # 解析交易所和类型
        ex_name = _resolve_exchange_name(symbol)
        ex_str = ex_name or "-"
        type_en = _resolve_symbol_type(symbol)
        type_str = _TYPE_NAME_MAP.get(type_en, type_en) if type_en else "-"

        price = d.get("price", d.get("latest_price", 0))
        open_p = d.get("open", 0)
        high = d.get("high", 0)
        low = d.get("low", 0)
        pre_close = d.get("pre_close", d.get("prev_close", price))
        volume = d.get("volume", 0)
        open_interest = d.get("open_interest", 0)
        change_pct = 0.0
        if pre_close and float(pre_close) != 0:
            change_pct = (float(price) - float(pre_close)) / float(pre_close) * 100

        rows.append({
            "代码": code,
            "名称": name,
            "类型": type_str,
            "交易所": ex_str,
            "最新价": f"{float(price):.2f}" if price else "-",
            "涨跌幅": f"{change_pct:+.2f}%" if change_pct else "-",
            "开盘": f"{float(open_p):.2f}" if open_p else "-",
            "最高": f"{float(high):.2f}" if high else "-",
            "最低": f"{float(low):.2f}" if low else "-",
            "昨收": f"{float(pre_close):.2f}" if pre_close else "-",
            "成交量": f"{int(float(volume)):,}" if volume else "-",
            "持仓": f"{int(float(open_interest)):,}" if open_interest else "-",
        })

    # 计算列宽并格式化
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
    """执行实时行情查询"""
    symbols_str: str = args.symbols
    output_format: str = args.format

    symbols = [s.strip() for s in symbols_str.split(",") if s.strip()]
    if not symbols:
        print("[错误] 未提供有效品种代码", file=sys.stderr)
        sys.exit(1)

    print(f"查询 {len(symbols)} 个品种实时行情...")
    try:
        quotes = _get_real_time_quotes(symbols)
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
                # 处理非JSON兼容类型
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
        print(_format_quotes_table(quotes, symbols))
