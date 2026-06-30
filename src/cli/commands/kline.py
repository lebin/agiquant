#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/cli/commands/kline.py

"""
K线历史数据查询命令

仅从本地CSV文件加载数据，不使用虚假数据。
"""

import json
import re
import sys
from datetime import datetime
from typing import Optional

import pandas as pd


# 支持的日期格式（按优先级排列，yyyyMMdd 为默认首选）
# (格式字符串, 是否包含时间部分)
_DATE_FORMATS = [
    ("%Y%m%d",             False),  # 20250630（默认）
    ("%Y-%m-%d",           False),  # 2025-06-30
    ("%Y/%m/%d",           False),  # 2025/06/30
    ("%Y.%m.%d",           False),  # 2025.06.30
    ("%Y%m%d%H%M%S",       True),   # 20250630150000
    ("%Y-%m-%d %H:%M:%S",  True),   # 2025-06-30 15:00:00
    ("%Y/%m/%d %H:%M:%S",  True),   # 2025/06/30 15:00:00
    ("%Y.%m.%d %H:%M:%S",  True),   # 2025.06.30 15:00:00
    ("%Y%m%d %H:%M:%S",    True),   # 20250630 15:00:00
    ("%Y%m%dT%H%M%S",      True),   # 20250630T150000 (ISO-like)
    ("%Y-%m-%dT%H:%M:%S",  True),   # 2025-06-30T15:00:00
]


def parse_date(date_str: str) -> str:
    """
    解析多种格式的日期字符串，返回标准化格式。

    支持的格式（按优先级尝试）：
        yyyyMMdd              20250630（默认）
        yyyy-MM-dd            2025-06-30
        yyyy/MM/dd            2025/06/30
        yyyy.MM.dd            2025.06.30
        yyyyMMddHHmmSS        20250630150000
        yyyy-MM-dd HH:mm:SS   2025-06-30 15:00:00
        yyyy/MM/dd HH:mm:SS   2025/06/30 15:00:00
        ...

    Args:
        date_str: 用户输入的日期字符串

    Returns:
        标准化为 yyyyMMdd 或 yyyyMMddHHmmSS 格式的字符串

    Raises:
        ValueError: 无法解析日期字符串
    """
    if not date_str or not date_str.strip():
        raise ValueError("日期字符串为空")

    date_str = date_str.strip()

    # 按优先级尝试显式格式
    for fmt, has_time in _DATE_FORMATS:
        try:
            dt = datetime.strptime(date_str, fmt)
            if has_time:
                return dt.strftime("%Y%m%d%H%M%S")
            else:
                return dt.strftime("%Y%m%d")
        except ValueError:
            continue

    # 回退：使用 pandas 自动推断（支持更多变体，如 2025-6-30 等）
    try:
        dt = pd.to_datetime(date_str)
        if dt.hour == 0 and dt.minute == 0 and dt.second == 0 and dt.microsecond == 0:
            return dt.strftime("%Y%m%d")
        else:
            return dt.strftime("%Y%m%d%H%M%S")
    except Exception:
        pass

    raise ValueError(
        f"无法解析日期字符串: {date_str!r}。"
        f"支持的格式: yyyyMMdd, yyyy-MM-dd, yyyy/MM/dd, "
        f"yyyy.MM.dd, yyyyMMddHHMMSS 等"
    )


# 用户输入的交易所简称 → SymbolRegistry 中的交易所代码
_EXCHANGE_MAP = {
    "SH": "SSE", "SZ": "SZSE", "BJ": "BSE",
    "SHFE": "SHFE", "DCE": "DCE", "CZCE": "CZCE",
    "CFFEX": "CFFEX", "INE": "INE", "GFEX": "GFEX",
}

# 交易所代码 → 中文名称（来源：trading_hours.py MARKETS + 标准代码映射）
_EXCHANGE_NAME_MAP = {
    "SH": "上交所", "SZ": "深交所", "BJ": "北交所",
    "SSE": "上交所", "SZSE": "深交所", "BSE": "北交所",
    "SHFE": "上期所", "DCE": "大商所", "CZCE": "郑商所",
    "CFFEX": "中金所", "INE": "能源中心", "GFEX": "广期所",
    "IDX": "指数", "INDEX": "指数",
}

# 品种类型 → 中文名称
_TYPE_NAME_MAP = {
    "stock": "股票", "futures": "期货", "fund": "基金", "index": "指数",
    "option": "期权", "unknown": "未知",
}


def _resolve_exchange_name(symbol: str) -> Optional[str]:
    """根据品种代码解析交易所中文名称"""
    if "." in symbol:
        ex_code = symbol.split(".")[1].upper()
        return _EXCHANGE_NAME_MAP.get(ex_code)
    return None


def _resolve_symbol_type(symbol: str) -> str:
    """根据品种代码解析类型（股票/期货/基金/指数）"""
    try:
        from src.core.utils.symbol_manager import SymbolManager
        manager = SymbolManager()
        return manager.get_symbol_type(symbol)
    except Exception:
        # 回退规则：基于交易所后缀快速判定
        if "." in symbol:
            ex = symbol.split(".")[1].upper()
            if ex in ("SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"):
                return "futures"
            if ex in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
                return "stock"
            if ex in ("IDX", "INDEX"):
                return "index"
        return "unknown"


def _resolve_symbol_name(symbol: str) -> Optional[str]:
    """根据品种代码解析中文名称（股票/基金/期货/指数）"""
    from src.core.utils.symbol_registry import SymbolRegistry

    reg = SymbolRegistry()

    # 1. 直接用完整 symbol 解析（期货和指数支持较好）
    result = reg.resolve_symbol(symbol)
    if result and result.get("name"):
        return result["name"]

    # 2. 去掉交易所后缀，用纯代码解析（股票/基金走这个路径）
    code = symbol.split(".")[0] if "." in symbol else symbol
    result = reg.resolve_symbol(code)
    if result and result.get("name"):
        return result["name"]

    # 3. 股票：用户可能用 .SH/.SZ，需要映射到 .SSE/.SZSE 再试
    if "." in symbol:
        code, ex = symbol.split(".")
        mapped_ex = _EXCHANGE_MAP.get(ex.upper(), ex.upper())
        if mapped_ex != ex.upper():
            result = reg.resolve_symbol(f"{code}.{mapped_ex}")
            if result and result.get("name"):
                return result["name"]

    # 4. 期货兜底：从 FuturesConfigManager 获取品种名称
    if "." in symbol:
        code, exchange = symbol.split(".")
        match = re.match(r"^([a-zA-Z]+)", code.lower())
        if match:
            prod_code = match.group(1)
            try:
                from src.config.futures_config_manager import FuturesConfigManager
                fcm = FuturesConfigManager()
                config = fcm.get_config(f"{prod_code}.{exchange.upper()}")
                if config and config.get("name"):
                    return config["name"]
            except Exception:
                pass

    return None


def _load_kline_data(symbol: str, frequency: str = "1d",
                     start: Optional[str] = None,
                     end: Optional[str] = None) -> pd.DataFrame:
    """从本地CSV加载K线数据"""
    from src.core.data.local_data.data_loader import BuiltinDataLoader
    loader = BuiltinDataLoader()
    df = loader.load_data(symbol, frequency, start_time=start, end_time=end)
    return df


def _normalize_kline_symbol(symbol: str) -> str:
    """
    标准化 K 线查询符号。

    处理规则（按优先级）：
    - jm2609.DCE → 直接使用（已有交易所+完整合约）
    - jm2609     → 补全交易所 → jm2609.DCE
    - jm09       → 展开月份缩写 → jm2609.DCE
    - jm00       → 价格加权指数，保持 → jm00.DCE
    - jm00.DCE   → 价格加权指数，保持 → jm00.DCE
    - jm         → 品种代码 → 解析为主力合约 → jm2609.DCE
    - jm.DCE     → 品种代码+交易所 → 解析为主力合约 → jm2609.DCE
    - 600000     → 股票代码 → 补全交易所 → 600000.SH
    - 000001     → 股票代码 → 补全交易所 → 000001.SZ
    - 600000.SH  → 股票代码+交易所 → 直接使用

    Returns:
        标准化后的 symbol（含交易所后缀的完整格式），无法解析时返回原值。
    """
    from src.core.utils.symbol_registry import SymbolRegistry
    from src.core.data.local_data.main_future import get_last_main_future_contract

    reg = SymbolRegistry()
    original = symbol.strip()

    # ---- 路径 A：含 . 分隔符（已有交易所或完整代码） ----
    if '.' in original:
        # A0: 指数统一使用 .IDX 后缀，保持不变
        #     resolve_symbol 对 zs_000001.IDX 返回 None，
        #     但 A2 会把 code=zs_000001 解析回 full_symbol=zs_000001（无 .IDX），
        #     导致 _parse_symbol 失败，因此必须优先保留。
        if original.startswith('zs_'):
            return original

        # A1: 尝试直接解析完整代码（如 jm2609.DCE, 600000.SH）
        result = reg.resolve_symbol(original)
        if result and result.get('contract_code'):
            return result['full_symbol']

        # A2: 可能是"品种代码.交易所"（如 jm.DCE, rb.SHFE）
        #     或"合约代码.交易所"无法被 registry 识别的情况
        code, ex = original.rsplit('.', 1)
        result2 = reg.resolve_symbol(code)
        if result2:
            prod_code = result2.get('prod_code')
            exchange = result2.get('exchange')
            contract_code = result2.get('contract_code')
            if contract_code:
                # 有合约代码，直接用 registry 解析结果
                return result2['full_symbol']
            if prod_code and exchange:
                # 裸品种代码 → 解析为主力合约
                ex_lower = exchange.lower()
                try:
                    main_contract = get_last_main_future_contract(ex_lower, prod_code)
                    if main_contract:
                        return f"{main_contract}.{exchange}"
                except Exception:
                    pass
                # 回退：保持原样
                return result2.get('full_symbol', original)

        # A3: 都解析不了，保持原样（可能是已存在的合法代码）
        return original

    # ---- 路径 D：指数代码（必须在 registry 解析前，因 registry 对指数的 full_symbol 不带 .IDX） ----
    if original.startswith('zs_'):
        return f"{original}.IDX"

    # ---- 路径 B：无 . 分隔符 ----
    result = reg.resolve_symbol(original)
    if result:
        contract_code = result.get('contract_code')
        if contract_code:
            # 有合约代码（含 00 加权指数）→ 直接用
            return result['full_symbol']

        # 裸品种代码（如 jm, rb）→ 解析为主力合约
        prod_code = result.get('prod_code')
        exchange = result.get('exchange')
        if prod_code and exchange:
            ex_lower = exchange.lower()
            try:
                main_contract = get_last_main_future_contract(ex_lower, prod_code)
                if main_contract:
                    return f"{main_contract}.{exchange}"
            except Exception:
                pass
            return result.get('full_symbol', original)

    # ---- 路径 C：registry 无法解析，尝试股票推断 ----
    if re.match(r'^\d{6}$', original):
        # 6 位纯数字 → 推断股票交易所
        prefix = original[:3]
        if prefix in ('000', '001', '002', '003', '300', '301'):
            return f"{original}.SZ"
        if prefix in ('600', '601', '603', '605', '688', '689'):
            return f"{original}.SH"
        if prefix == '920':
            return f"{original}.BJ"
        # 无法判断，默认深交所
        return f"{original}.SZ"

    # 无法解析，返回原值
    return original


def _dt_format(frequency: str) -> str:
    """根据频率返回日期显示格式：日线及以上不显示时分秒"""
    freq = frequency.lower()
    if freq in ("1d", "1w", "1m", "d", "w", "m"):
        return "%Y-%m-%d"
    return "%Y-%m-%d %H:%M:%S"


def _format_table(df: pd.DataFrame, frequency: str,
                  limit: Optional[int] = None,
                  head_n: Optional[int] = None, tail_n: Optional[int] = None,
                  fields: Optional[str] = None) -> str:
    """格式化DataFrame为表格字符串"""
    if df.empty:
        return "(无数据)"

    # 字段筛选
    display_df = df.copy()
    if fields:
        wanted = [f.strip() for f in fields.split(",")]
        available = [f for f in wanted if f in display_df.columns]
        if available:
            display_df = display_df[available]

    # 截取行
    if limit and limit > 0:
        display_df = display_df.tail(limit)
    if head_n and head_n > 0:
        display_df = display_df.head(head_n)
    if tail_n and tail_n > 0:
        display_df = display_df.tail(tail_n)

    date_fmt = _dt_format(frequency)

    # 将索引（日期）提升为列，方便显示
    index_name = display_df.index.name or "datetime"
    display_df = display_df.reset_index()
    if pd.api.types.is_datetime64_any_dtype(display_df[index_name]):
        display_df[index_name] = display_df[index_name].dt.strftime(date_fmt)

    # 格式化数值列和日期列
    # 大额列（成交金额、成交量、持仓量等）使用千分位格式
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

    # 将Timestamp转为字符串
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


def _normalize_close_time(df: pd.DataFrame, frequency: str) -> pd.DataFrame:
    """对日线及以上周期的K线，将 index 时间统一为收盘时间 15:15:00"""
    freq = frequency.lower()
    if freq in ("1d", "1w", "1m", "d", "w", "m"):
        normalized = pd.to_datetime(df.index.date) + pd.Timedelta(hours=15, minutes=15)
        # 保留时区信息（如果有）
        if df.index.tz is not None:
            try:
                normalized = normalized.tz_localize(df.index.tz)
            except Exception:
                pass
        df = df.copy()
        df.index = normalized
        df.index.name = df.index.name or "datetime"
    return df


def _format_date_display(date_str: str) -> str:
    """
    将标准化日期（yyyyMMdd 或 yyyyMMddHHMMSS）转为人类可读格式。
    yyyyMMdd → yyyy-MM-dd，yyyyMMddHHMMSS → yyyy-MM-dd HH:MM:SS
    """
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


def cmd_kline(args):
    """执行K线数据查询"""
    symbol: str = args.symbol
    frequency: str = args.frequency
    start_raw: Optional[str] = args.start
    end_raw: Optional[str] = args.end
    limit: Optional[int] = args.limit
    output_format: str = args.format
    head_n: Optional[int] = args.head
    tail_n: Optional[int] = args.tail
    fields: Optional[str] = getattr(args, "fields", None)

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

    # 标准化 symbol：裸品种→主力合约，月份缩写→完整合约，00→加权指数，股票→补全交易所
    original_symbol = symbol
    normalized_symbol = _normalize_kline_symbol(symbol)
    if normalized_symbol != original_symbol:
        pass  # 静默标准化（如需调试可打印日志）

    # 如果既没有start/end也没有limit，默认显示最近20条
    if not start and not end and not limit:
        limit = 20

    try:
        df = _load_kline_data(normalized_symbol, frequency, start, end)
    except Exception as e:
        print(f"[错误] 加载数据失败: {e}", file=sys.stderr)
        sys.exit(1)

    if df.empty:
        print(f"[提示] 品种 {normalized_symbol} 无本地K线数据（周期={frequency}）")
        print("  数据路径: {DATA_ROOT}/code/d/{{exchange}}/{{sub_dir}}/{{code}}_{{freq}}.csv")
        print("  请确保数据文件存在，或使用 agiquant.sh kline --force 同步数据")
        sys.exit(0)

    # 默认显示核心字段（含成交金额、持仓量、换手率等）
    if not fields:
        # 按优先级排列：OHLCV + 成交金额 + 持仓量 + 换手率
        default_fields = ["open", "high", "low", "close", "volume", "amount"]
        for extra in ["open_interest", "turnover_rate"]:
            if extra in df.columns:
                default_fields.append(extra)
        fields = ",".join(default_fields)

    # 日线及以上周期：时间归一化为收盘时间 15:15:00
    df = _normalize_close_time(df, frequency)

    # 解析品种名称、类型和交易所（使用标准化后的 symbol）
    name = _resolve_symbol_name(normalized_symbol)
    name_str = f" ({name})" if name else ""
    type_en = _resolve_symbol_type(normalized_symbol)
    type_str = _TYPE_NAME_MAP.get(type_en, type_en) if type_en else ""
    type_str = f"  类型: {type_str}" if type_str else ""
    ex_code = normalized_symbol.split(".")[1].upper() if "." in normalized_symbol else ""
    ex_name = _resolve_exchange_name(normalized_symbol)
    ex_str = f"  交易所: {ex_code} ({ex_name})" if ex_name else ""

    # 如果需要，显示原始输入和标准化结果
    if normalized_symbol != original_symbol:
        print(f"输入: {original_symbol} → 标准化: {normalized_symbol}")
    print(f"品种: {normalized_symbol}{name_str}{type_str}{ex_str}  周期: {frequency}  数据条数: {len(df)}")
    if start_display:
        print(f"起始: {start_display}", end="  ")
    if end_display:
        print(f"截止: {end_display}", end="")
    if start_display or end_display:
        print()
    print("-" * 80)

    if output_format == "json":
        print(_format_json(df, frequency, limit, head_n, tail_n, fields))
    elif output_format == "csv":
        print(_format_csv(df, frequency, limit, head_n, tail_n, fields))
    else:
        print(_format_table(df, frequency, limit, head_n, tail_n, fields))
