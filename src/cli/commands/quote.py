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
from typing import Any, Dict, List, Optional

from src.cli.commands.kline import (
    _resolve_symbol_name, _resolve_exchange_name, _resolve_symbol_type,
    _TYPE_NAME_MAP, _normalize_kline_symbol,
)

# 交易所代码映射：长名称 → API 短代码
# K线标准化可能输出 SZSE/SSE/BSE，但行情 API 需要 SZ/SH/BJ
_EXCHANGE_TO_API = {
    "SZSE": "SZ",
    "SSE": "SH",
    "BSE": "BJ",
    # 指数：保持 .IDX 后缀供 gateway _classify_symbol 识别
    "IDX": "IDX",
}

# 期货交易所集合（strip 后缀用）
_FUTURES_EXCHANGES = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}


def _to_quote_symbol(symbol: str) -> str:
    """
    将标准化后的 K 线 symbol 转为行情网关兼容格式。

    - 股票: SZSE→SZ, SSE→SH, BSE→BJ（API 使用短交易所代码）
    - 期货: 保持交易所后缀（网关依赖后缀做品种分类，sina_utils 内部自动去除）
    - 其他: 保持不变

    Args:
        symbol: 已通过 _normalize_kline_symbol 标准化的品种代码

    Returns:
        行情网关兼容的品种代码
    """
    if "." in symbol:
        code, exchange = symbol.split(".")
        exchange = exchange.upper()
        if exchange in _FUTURES_EXCHANGES:
            return symbol  # 保留后缀，由 sina_utils 内部剥离
        short_ex = _EXCHANGE_TO_API.get(exchange, exchange)
        return f"{code}.{short_ex}"
    return symbol


def _get_real_time_quotes(symbols: List[str]) -> list:
    """获取实时行情，返回统一列表格式

    指数行情使用搜狐缓存（1分钟有效，一次获取全量），无需经过网关健康检查，
    避免网络阻塞。非指数品种仍走统一网关。
    """
    from src.core.data.market_data_gateway import MarketDataGateway

    # ---- 分离指数和非指数 ----
    index_symbols = []
    non_index = []
    for s in symbols:
        if "." in s and s.split(".", 1)[1].upper() == "IDX":
            index_symbols.append(s)
        else:
            non_index.append(s)

    quote_list = []

    # 指数：直接用搜狐缓存（1分钟有效，一次请求获取所有指数，无需健康检查）
    if index_symbols:
        try:
            from src.core.data.sohu_utils import get_all_index_quotation
            all_idx = get_all_index_quotation()
            # 转为 {sec_code: Quotation} map（搜狐返回的 sec_code 如 zs_000001）
            idx_map: Dict[str, Any] = {q.sec_code: q for q in all_idx}
            for s in index_symbols:
                code = s.split(".")[0]  # zs_000001
                if code in idx_map:
                    quote_list.append(idx_map[code])
        except Exception as e:
            print(f"[警告] 搜狐指数行情查询失败: {e}", file=sys.stderr)

    # 非指数：走统一网关
    if non_index:
        gw = MarketDataGateway()
        try:
            result = gw.get_full_tick(non_index)
            if result:
                for s in non_index:
                    if s in result:
                        quote_list.append(result[s])
                        continue
                    # 大小写不敏感匹配
                    found = False
                    for k, v in result.items():
                        if k.upper() == s.upper():
                            quote_list.append(v)
                            found = True
                            break
                    if found:
                        continue
                    # 纯代码匹配（如 "000001" 匹配 "000001.SZ" 或反之）
                    pure = s.split(".")[0] if "." in s else s
                    for k, v in result.items():
                        k_pure = k.split(".")[0] if "." in k else k
                        if k_pure.upper() == pure.upper():
                            quote_list.append(v)
                            break
            # 非指数也没拿到数据
            if len(quote_list) < len(symbols) and list(result.values()):
                quote_list.extend(list(result.values()))
        except Exception as e:
            print(f"[警告] MarketDataGateway 查询失败: {e}", file=sys.stderr)
            # 降级：使用新浪/腾讯直接查询（指数已绕开，这里只降级非指数）
            quote_list.extend(_fallback_quotes(non_index))

    return quote_list


def _fallback_quotes(symbols: List[str]) -> list:
    """降级方案：直接用新浪/腾讯工具查询"""
    futures = []
    stocks = []
    indexes = []
    for s in symbols:
        if "." in s:
            code, ex = s.split(".")
            if ex.upper() in ("SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"):
                futures.append(s)
            elif ex.upper() in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
                stocks.append(s)
            elif ex.upper() == "IDX":
                indexes.append(s)
            else:
                stocks.append(s)
        else:
            # 纯代码（无交易所后缀）：通过 futures_config 判断是否为期货
            from src.config.futures_config_manager import FuturesConfigManager
            import re
            base = re.sub(r"\d+", "", s).upper()
            try:
                manager = FuturesConfigManager()
                manager._ensure_loaded()
                config = manager.get_config_by_code(base)
                if config:
                    futures.append(s)
                else:
                    stocks.append(s)
            except Exception:
                # 按首字符推断：数字开头 → 股票，字母开头 → 期货
                if s[0].isalpha():
                    futures.append(s)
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

    if indexes:
        try:
            from src.core.data.sohu_utils import get_all_index_quotation
            all_idx = get_all_index_quotation()
            requested_codes = {s.split(".")[0] for s in indexes}
            for q in all_idx:
                if q.sec_code in requested_codes:
                    results.append(q)
        except Exception as e:
            print(f"[警告] 搜狐指数行情查询失败: {e}", file=sys.stderr)

    return results


def _format_quotes_table(quotes: list, symbols: List[str]) -> str:
    """格式化为表格，使用 SymbolRegistry 解析品种名称确保准确性"""
    if not quotes:
        return "(无数据)"

    # 判断是否为期货（用于价格格式化精度）
    FUTURES_EXCHANGES = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}

    def _format_price(val, symbol: str = "") -> str:
        """根据品种类型格式化价格"""
        if val is None:
            return "-"
        fval = float(val)
        if fval == 0:
            return "-"
        # 期货：最多3位小数，股票/基金：2位小数
        if symbol and "." in symbol:
            ex = symbol.split(".")[-1].upper()
            if ex in FUTURES_EXCHANGES:
                # 格式化并去除尾部多余零，但至少保留1位小数
                return f"{fval:.3f}".rstrip("0").rstrip(".")
        return f"{fval:.2f}"

    def _format_int(val) -> str:
        """格式化整数（量能）"""
        if val is None:
            return "-"
        return f"{int(float(val)):,}"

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

        # 行情时间
        raw_date = d.get("date", "")
        if raw_date and "T" in str(raw_date):
            # ISO格式: "2026-06-30T22:02:04" → "2026-06-30 22:02:04"
            try:
                dt_part, tm_part = str(raw_date).split("T")
                tm_part = tm_part.split(".")[0]  # 去掉微秒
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
    """执行实时行情查询（自动标准化品种代码）"""
    symbols_str: str = args.symbols
    output_format: str = args.format

    raw_symbols = [s.strip() for s in symbols_str.split(",") if s.strip()]
    if not raw_symbols:
        print("[错误] 未提供有效品种代码", file=sys.stderr)
        sys.exit(1)

    # 标准化品种代码：裸品种→主力合约，月份缩写→完整合约，股票→补全交易所
    kline_symbols = []
    for s in raw_symbols:
        normalized = _normalize_kline_symbol(s)
        kline_symbols.append(normalized)

    # 转为行情 API 兼容格式（股票: 短交易所代码, 期货: 去除交易所后缀）
    symbols = [_to_quote_symbol(s) for s in kline_symbols]

    # 显示标准化映射（用 K 线格式展示，因为更易于阅读）
    print(f"查询 {len(symbols)} 个品种实时行情...", end="")
    if any(n != r for n, r in zip(kline_symbols, raw_symbols)):
        mapped = ", ".join(f"{r}→{n}" for r, n in zip(raw_symbols, kline_symbols) if r != n)
        print(f"  ({mapped})")
    else:
        print()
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
        print(_format_quotes_table(quotes, kline_symbols))
