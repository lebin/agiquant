#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/market_service.py

"""
共享行情数据服务层

功能：
1. 品种代码标准化（symbol normalization）
2. K线数据获取（智能路由：本地日线 / 外部接口分钟线）
3. 实时行情获取（通过行情网关）
4. 分时图数据获取（通过新浪K线接口）
5. 品种元数据解析（名称/类型/交易所）

设计原则：
- CLI、market_api、admin_api 统一通过本服务获取行情数据
- 数据源路由逻辑集中管理，避免分散重复
- 不依赖 Web 框架（可独立运行）
- 日线数据从本地 CSV 加载，其他频率通过外部接口（tqsdk/新浪）
"""

import json
import re
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from src.core.utils.logger import logger


# ============================================================
# 常量
# ============================================================

# 支持的日期格式（按优先级排列，yyyyMMdd 为默认首选）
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

# 用户输入的交易所简称 → SymbolRegistry 中的交易所代码
_EXCHANGE_MAP = {
    "SH": "SSE", "SZ": "SZSE", "BJ": "BSE",
    "SHFE": "SHFE", "DCE": "DCE", "CZCE": "CZCE",
    "CFFEX": "CFFEX", "INE": "INE", "GFEX": "GFEX",
}

# 交易所代码 → 中文名称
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

# 交易所代码映射：长名称 → API 短代码
_EXCHANGE_TO_API = {
    "SZSE": "SZ", "SSE": "SH", "BSE": "BJ",
    "IDX": "IDX",
}

# 期货交易所集合
_FUTURES_EXCHANGES = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}

# 日线及以上频率（区分大小写：1M=月线，1m=分钟线）
# 这些频率可以从本地日线数据加载后重采样得到
_DAILY_AND_ABOVE = {"1d", "1w", "1M", "3M", "6M", "1Y"}

# 日线→高周期重采样规则
_FREQ_RESAMPLE_MAP = {
    "1w": "W",      # 周线
    "1M": "ME",     # 月线（Month End）
    "3M": "QE",     # 季线（Quarter End）
    "6M": "6ME",    # 半年线
    "1Y": "YE",     # 年线（Year End）
}

# 分钟/小时级频率（需要外部接口）
_INTRADAY_FREQUENCIES = {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "8h", "12h"}


# ============================================================
# 日期解析
# ============================================================

def parse_date(date_str: str) -> str:
    """
    解析多种格式的日期字符串，返回标准化格式 yyyyMMdd 或 yyyyMMddHHmmSS。

    Args:
        date_str: 用户输入的日期字符串

    Returns:
        标准化日期字符串

    Raises:
        ValueError: 无法解析
    """
    if not date_str or not date_str.strip():
        raise ValueError("日期字符串为空")

    date_str = date_str.strip()

    for fmt, has_time in _DATE_FORMATS:
        try:
            dt = datetime.strptime(date_str, fmt)
            if has_time:
                return dt.strftime("%Y%m%d%H%M%S")
            else:
                return dt.strftime("%Y%m%d")
        except ValueError:
            continue

    # 回退：pandas 自动推断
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


# ============================================================
# 品种代码标准化与解析
# ============================================================

def normalize_kline_symbol(symbol: str) -> str:
    """
    标准化 K 线查询符号。

    处理规则（按优先级）：
    - jm2609.DCE → 直接使用（已有交易所+完整合约）
    - jm2609     → 补全交易所 → jm2609.DCE
    - jm09       → 展开月份缩写 → jm2609.DCE
    - jm00       → 价格加权指数 → jm00.DCE
    - jm         → 裸品种 → 解析为主力合约 → jm2609.DCE
    - 600000     → 股票代码 → 补全交易所 → 600000.SH
    - 000001     → 股票代码 → 补全交易所 → 000001.SZ

    Returns:
        标准化后的 symbol（含交易所后缀的完整格式），无法解析时返回原值。
    """
    from src.core.utils.symbol_registry import SymbolRegistry
    from src.core.data.local_data.main_future import get_last_main_future_contract

    reg = SymbolRegistry()
    original = symbol.strip()

    # ---- 路径 A：含 . 分隔符（已有交易所或完整代码） ----
    if '.' in original:
        if original.startswith('zs_'):
            return original

        result = reg.resolve_symbol(original)
        if result and result.get('contract_code'):
            return result['full_symbol']

        code, ex = original.rsplit('.', 1)
        result2 = reg.resolve_symbol(code)
        if result2:
            prod_code = result2.get('prod_code')
            exchange = result2.get('exchange')
            contract_code = result2.get('contract_code')
            if contract_code:
                return result2['full_symbol']
            if prod_code and exchange:
                ex_lower = exchange.lower()
                try:
                    main_contract = get_last_main_future_contract(ex_lower, prod_code)
                    if main_contract:
                        return f"{main_contract}.{exchange}"
                except Exception:
                    pass
                return result2.get('full_symbol', original)

        return original

    # ---- 路径 D：指数代码（必须在 registry 解析前） ----
    if original.startswith('zs_'):
        return f"{original}.IDX"

    # ---- 路径 B：无 . 分隔符 ----
    result = reg.resolve_symbol(original)
    if result:
        contract_code = result.get('contract_code')
        if contract_code:
            return result['full_symbol']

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

    # ---- 路径 C：股票推断 ----
    if re.match(r'^\d{6}$', original):
        prefix = original[:3]
        if prefix in ('000', '001', '002', '003', '300', '301'):
            return f"{original}.SZ"
        if prefix in ('600', '601', '603', '605', '688', '689'):
            return f"{original}.SH"
        if prefix == '920':
            return f"{original}.BJ"
        return f"{original}.SZ"

    return original


def resolve_symbol_name(symbol: str) -> Optional[str]:
    """根据品种代码解析中文名称"""
    from src.core.utils.symbol_registry import SymbolRegistry

    reg = SymbolRegistry()

    result = reg.resolve_symbol(symbol)
    if result and result.get("name"):
        return result["name"]

    code = symbol.split(".")[0] if "." in symbol else symbol
    result = reg.resolve_symbol(code)
    if result and result.get("name"):
        return result["name"]

    if "." in symbol:
        code, ex = symbol.split(".")
        mapped_ex = _EXCHANGE_MAP.get(ex.upper(), ex.upper())
        if mapped_ex != ex.upper():
            result = reg.resolve_symbol(f"{code}.{mapped_ex}")
            if result and result.get("name"):
                return result["name"]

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


def resolve_symbol_type(symbol: str) -> str:
    """根据品种代码解析类型（stock/futures/fund/index）"""
    try:
        from src.core.utils.symbol_manager import SymbolManager
        manager = SymbolManager()
        return manager.get_symbol_type(symbol)
    except Exception:
        if "." in symbol:
            ex = symbol.split(".")[1].upper()
            if ex in _FUTURES_EXCHANGES:
                return "futures"
            if ex in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
                return "stock"
            if ex in ("IDX", "INDEX"):
                return "index"
        return "unknown"


def resolve_exchange_name(symbol: str) -> Optional[str]:
    """根据品种代码解析交易所中文名称"""
    if "." in symbol:
        ex_code = symbol.split(".")[1].upper()
        return _EXCHANGE_NAME_MAP.get(ex_code)
    return None


def to_quote_symbol(symbol: str) -> str:
    """
    将标准化后的 K 线 symbol 转为行情网关兼容格式。

    - 股票: SZSE→SZ, SSE→SH, BSE→BJ
    - 期货: 保持交易所后缀
    - 其他: 保持不变
    """
    if "." in symbol:
        code, exchange = symbol.split(".")
        exchange = exchange.upper()
        if exchange in _FUTURES_EXCHANGES:
            return symbol
        short_ex = _EXCHANGE_TO_API.get(exchange, exchange)
        return f"{code}.{short_ex}"
    return symbol


def normalize_symbols(raw_symbols: List[str]) -> List[Tuple[str, str]]:
    """
    批量标准化品种代码。

    Args:
        raw_symbols: 原始品种代码列表

    Returns:
        [(原始代码, 标准化后代码), ...]
    """
    result = []
    for s in raw_symbols:
        s = s.strip()
        if s:
            normalized = normalize_kline_symbol(s)
            result.append((s, normalized))
    return result


# ============================================================
# K线数据加载
# ============================================================

def _load_kline_local(symbol: str, frequency: str = "1d",
                      start: Optional[str] = None,
                      end: Optional[str] = None) -> pd.DataFrame:
    """从本地 CSV 加载K线数据"""
    from src.core.data.local_data.data_loader import BuiltinDataLoader
    loader = BuiltinDataLoader()
    return loader.load_data(symbol, frequency, start_time=start, end_time=end)


def _load_kline_sina(symbol: str, frequency: str = "1d",
                     start: Optional[str] = None,
                     end: Optional[str] = None,
                     data_length: int = 10000) -> pd.DataFrame:
    """
    通过新浪接口获取K线数据。

    支持：股票/基金/指数 的日线及分钟线，无需认证。

    Args:
        data_length: 获取K线根数，默认 10000
    """
    try:
        from src.core.data.sina_utils import get_kline
        return get_kline(symbol, frequency, data_length)
    except Exception as e:
        logger.warning(f"新浪K线获取失败 {symbol} ({frequency}): {e}")
        return pd.DataFrame()


def _load_kline_tqsdk(symbol: str, frequency: str = "1d",
                       start: Optional[str] = None,
                       end: Optional[str] = None,
                       data_length: int = 3600) -> pd.DataFrame:
    """
    通过 tqsdk 获取期货K线数据。

    需要配置 TQ_USERNAME / TQ_PASSWORD。

    Args:
        data_length: 获取的K线根数，默认 3600。
                     分钟线/h线建议 3600，日线可根据需要调整。
    """
    try:
        from src.core.data.tqsdk_adapter import TqSdkDataSource
        ds = TqSdkDataSource()
        return ds.get_history(symbol, frequency, start, end, data_length=data_length)
    except Exception as e:
        logger.warning(f"tqsdk 获取K线失败 {symbol} ({frequency}): {e}")
        return pd.DataFrame()


def _resample_daily_to_higher(df: pd.DataFrame, frequency: str) -> pd.DataFrame:
    """
    将日线数据重采样为周/月/季/年线。

    Args:
        df: 日线 DataFrame（datetime 索引，含 OHLCV 列）
        frequency: 目标频率（1w/1M/3M/6M/1Y）

    Returns:
        重采样后的 DataFrame
    """
    if df.empty or frequency == "1d":
        return df

    rule = _FREQ_RESAMPLE_MAP.get(frequency)
    if not rule:
        logger.warning(f"不支持的重采样频率: {frequency}")
        return df

    # 构建聚合规则
    agg_rules = {}
    for col in ['open', 'high', 'low', 'close', 'volume', 'amount']:
        if col in df.columns:
            if col == 'volume':
                agg_rules[col] = 'sum'
            elif col == 'amount':
                agg_rules[col] = 'sum'
            elif col == 'high':
                agg_rules[col] = 'max'
            elif col == 'low':
                agg_rules[col] = 'min'
            else:
                agg_rules[col] = 'first'  # open
    # close 使用 last
    if 'close' in df.columns:
        agg_rules['close'] = 'last'

    # 持仓量、换手率等：取最后一个值
    for col in ['open_interest', 'turnover_rate', 'holding_amount']:
        if col in df.columns:
            agg_rules[col] = 'last'

    if not agg_rules:
        return df

    try:
        resampled = df.resample(rule).agg(agg_rules)
        # 删除全 NaN 的行
        resampled = resampled.dropna(how='all')
        resampled.index.name = df.index.name or 'datetime'
        return resampled
    except Exception as e:
        logger.warning(f"日线重采样失败 ({frequency}): {e}")
        return df


def get_kline_data(symbol: str, frequency: str = "1d",
                   start: Optional[str] = None,
                   end: Optional[str] = None,
                   data_length: int = 3600) -> pd.DataFrame:
    """
    获取K线数据（智能路由）。

    路由规则：
    - 日线及以上 (1d/1w/1M/3M/1Y) → 优先本地日线 CSV，再回退新浪K线，
      非日线频率自动从日线重采样。
    - 期货分钟线/小时线 → tqsdk（必须配置 TQ_USERNAME/TQ_PASSWORD）
    - 股票/基金/指数分钟线/小时线 → 新浪K线（无需认证）

    Args:
        symbol: 标准化后的品种代码
        frequency: K线周期
        start: 开始日期 (yyyyMMdd 或 yyyyMMddHHmmSS)
        end: 结束日期 (yyyyMMdd 或 yyyyMMddHHmmSS)
        data_length: tqsdk 获取K线根数，默认 3600（仅对分钟线/小时线生效）

    Returns:
        pandas DataFrame，索引为 datetime
    """
    # ---- 日线及以上：从本地日线加载，必要时重采样 ----
    if frequency in _DAILY_AND_ABOVE:
        df = pd.DataFrame()
        try:
            df = _load_kline_local(symbol, "1d", start, end)
        except Exception as e:
            logger.debug(f"本地K线加载失败 {symbol} (1d): {e}")

        # 本地无数据时回退新浪K线
        if df.empty:
            logger.debug(f"本地无日线数据，回退新浪K线: {symbol}")
            try:
                df = _load_kline_sina(symbol, "1d", start, end)
            except Exception as e:
                logger.debug(f"新浪日线也失败 {symbol}: {e}")

        if df.empty:
            return df

        # 非日线频率 → 重采样
        if frequency != "1d":
            df = _resample_daily_to_higher(df, frequency)

        return df

    # ---- 分钟线/小时线：走外部接口 ----
    freq_lower = frequency.lower()
    symbol_type = resolve_symbol_type(symbol)

    if symbol_type == "futures":
        # 期货：仅使用 tqsdk（必须配置 TQ_USERNAME / TQ_PASSWORD）
        return _load_kline_tqsdk(symbol, freq_lower, start, end, data_length=data_length)
    else:
        # 股票/基金/指数 → 新浪K线
        return _load_kline_sina(symbol, freq_lower, start, end)


def get_kline_batch(symbols: List[str], frequency: str = "1d",
                    start: Optional[str] = None,
                    end: Optional[str] = None) -> Dict[str, pd.DataFrame]:
    """
    批量获取K线数据。

    Args:
        symbols: 标准化后的品种代码列表
        frequency: K线周期
        start: 开始日期
        end: 结束日期

    Returns:
        {symbol: DataFrame, ...}
    """
    results = {}
    for sym in symbols:
        try:
            df = get_kline_data(sym, frequency, start, end)
            results[sym] = df
        except Exception as e:
            logger.warning(f"批量K线获取失败 {sym}: {e}")
            results[sym] = pd.DataFrame()
    return results


# ============================================================
# 实时行情
# ============================================================

def get_realtime_quotes(symbols: List[str]) -> list:
    """
    获取实时行情，返回统一列表格式。

    指数行情使用搜狐缓存（1分钟有效），非指数走 MarketDataGateway。
    """
    from src.core.data.market_data_gateway import MarketDataGateway

    # 分离指数和非指数
    index_symbols = []
    non_index = []
    for s in symbols:
        if "." in s and s.split(".", 1)[1].upper() == "IDX":
            index_symbols.append(s)
        else:
            non_index.append(s)

    quote_list = []

    # 指数：搜狐缓存
    if index_symbols:
        try:
            from src.core.data.sohu_utils import get_all_index_quotation
            all_idx = get_all_index_quotation()
            idx_map: Dict[str, Any] = {q.sec_code: q for q in all_idx}
            for s in index_symbols:
                code = s.split(".")[0]
                if code in idx_map:
                    quote_list.append(idx_map[code])
        except Exception as e:
            logger.warning(f"搜狐指数行情查询失败: {e}")

    # 非指数：统一网关
    if non_index:
        gw = MarketDataGateway()
        try:
            result = gw.get_full_tick(non_index)
            if result:
                for s in non_index:
                    if s in result:
                        quote_list.append(result[s])
                        continue
                    found = False
                    for k, v in result.items():
                        if k.upper() == s.upper():
                            quote_list.append(v)
                            found = True
                            break
                    if found:
                        continue
                    pure = s.split(".")[0] if "." in s else s
                    for k, v in result.items():
                        k_pure = k.split(".")[0] if "." in k else k
                        if k_pure.upper() == pure.upper():
                            quote_list.append(v)
                            break
        except Exception as e:
            logger.warning(f"MarketDataGateway 查询失败: {e}")
            quote_list.extend(_fallback_quotes(non_index))

    return quote_list


def _fallback_quotes(symbols: List[str]) -> list:
    """降级方案：直接用新浪/腾讯工具查询"""
    futures_list = []
    stocks_list = []
    indexes_list = []
    for s in symbols:
        if "." in s:
            code, ex = s.split(".")
            if ex.upper() in _FUTURES_EXCHANGES:
                futures_list.append(s)
            elif ex.upper() in ("SH", "SZ", "BJ", "SSE", "SZSE", "BSE"):
                stocks_list.append(s)
            elif ex.upper() == "IDX":
                indexes_list.append(s)
            else:
                stocks_list.append(s)
        else:
            from src.config.futures_config_manager import FuturesConfigManager
            base = re.sub(r"\d+", "", s).upper()
            try:
                manager = FuturesConfigManager()
                manager._ensure_loaded()
                config = manager.get_config_by_code(base)
                if config:
                    futures_list.append(s)
                else:
                    stocks_list.append(s)
            except Exception:
                if s[0].isalpha():
                    futures_list.append(s)
                else:
                    stocks_list.append(s)

    results = []
    if futures_list:
        try:
            from src.core.data.sina_utils import get_futures_quote_str
            results.extend(get_futures_quote_str(",".join(futures_list)))
        except Exception as e:
            logger.warning(f"新浪期货行情查询失败: {e}")

    if stocks_list:
        try:
            from src.core.data.tencent_utils import get_stock_quote_str
            results.extend(get_stock_quote_str(",".join(stocks_list)))
        except Exception as e:
            logger.warning(f"腾讯股票行情查询失败: {e}")

    if indexes_list:
        try:
            from src.core.data.sohu_utils import get_all_index_quotation
            all_idx = get_all_index_quotation()
            requested_codes = {s.split(".")[0] for s in indexes_list}
            for q in all_idx:
                if q.sec_code in requested_codes:
                    results.append(q)
        except Exception as e:
            logger.warning(f"搜狐指数行情查询失败: {e}")

    return results


def get_tick_data(symbol: str) -> Dict[str, Any]:
    """
    获取单个品种的最新Tick数据。

    Returns:
        {symbol, price, open, high, low, close, prev_close, change, change_pct,
         volume, amount, bid_price, ask_price, timestamp, error}
    """
    try:
        quote_symbol = to_quote_symbol(symbol)
        quotes = get_realtime_quotes([quote_symbol])

        if not quotes:
            return {
                "symbol": symbol,
                "error": True,
                "message": "无法获取行情数据"
            }

        quote = quotes[0]
        d = quote.to_dict() if hasattr(quote, "to_dict") else quote

        last_price = float(d.get('last_price', d.get('price', d.get('latest_price', 0))))
        prev_close = float(d.get('prev_close', d.get('close', last_price or 1)))
        change = last_price - prev_close
        change_pct = (change / prev_close * 100) if prev_close != 0 else 0

        timestamp = d.get('date', d.get('timestamp', ''))
        if hasattr(timestamp, 'isoformat'):
            timestamp = timestamp.isoformat()
        elif hasattr(timestamp, '__str__'):
            timestamp = str(timestamp)

        return {
            "symbol": symbol,
            "price": round(last_price, 2),
            "bid_price": float(d.get('bid_price', 0)),
            "ask_price": float(d.get('ask_price', 0)),
            "volume": int(float(d.get('volume', d.get('turnover_volume', 0)))),
            "amount": float(d.get('amount', d.get('turnover_amount', 0))),
            "high": float(d.get('high', d.get('highest', 0))),
            "low": float(d.get('low', d.get('lowest', 0))),
            "open": float(d.get('open', 0)),
            "close": float(d.get('close', 0)),
            "prev_close": round(prev_close, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "timestamp": timestamp or datetime.now().isoformat(),
            "error": False
        }
    except Exception as e:
        logger.error(f"获取Tick数据失败 {symbol}: {e}")
        return {
            "symbol": symbol,
            "error": True,
            "message": str(e)
        }


def get_batch_tick(symbols: List[str]) -> Dict[str, Dict]:
    """
    批量获取实时行情。

    Args:
        symbols: 品种代码列表

    Returns:
        {symbol: {price, open, high, low, prev_close, change, change_pct, volume, amount}}
    """
    quote_symbols = [to_quote_symbol(s) for s in symbols]
    quotes = get_realtime_quotes(quote_symbols)

    result = {}
    for sym in symbols:
        qs = to_quote_symbol(sym)
        found = None
        for q in quotes:
            d = q.to_dict() if hasattr(q, "to_dict") else q
            sec_code = str(d.get('sec_code', ''))
            # 精确匹配
            if sec_code == qs:
                found = q
                break
            # 大小写不敏感
            if sec_code.upper() == qs.upper():
                found = q
                break
            # 纯代码匹配
            pure_qs = qs.split(".")[0] if "." in qs else qs
            pure_sec = sec_code.split(".")[0] if "." in sec_code else sec_code
            if pure_sec.upper() == pure_qs.upper():
                found = q
                break

        if found is None:
            continue

        d = found.to_dict() if hasattr(found, "to_dict") else found
        last = float(d.get('last_price', d.get('price', d.get('latest_price', 0))))
        prev = float(d.get('prev_close', d.get('close', last or 1)))
        chg = last - prev

        result[sym] = {
            "symbol": sym,
            "price": round(last, 2),
            "open": round(float(d.get('open', 0)), 2),
            "high": round(float(d.get('high', d.get('highest', 0))), 2),
            "low": round(float(d.get('low', d.get('lowest', 0))), 2),
            "prev_close": round(prev, 2),
            "change": round(chg, 2),
            "change_pct": round((chg / prev * 100) if prev else 0, 2),
            "volume": int(float(d.get('volume', d.get('turnover_volume', 0)))),
            "amount": float(d.get('amount', d.get('turnover_amount', 0))),
        }

    return result


def get_index_quotes() -> List[Dict]:
    """
    获取默认指数实时行情。

    Returns:
        指数行情列表 [{symbol, name, exchange, market, _realtime: {...}}]
    """
    DEFAULT_INDICES = [
        ("zs_000001", "上证指数"), ("zs_399001", "深证成指"),
        ("zs_399006", "创业板指"), ("zs_000300", "沪深300"),
        ("zs_000016", "上证50"), ("zs_000905", "中证500"),
        ("zs_000852", "中证1000"),
    ]

    # 批量获取指数行情
    index_symbols = [f"{code}.IDX" for code, _ in DEFAULT_INDICES]
    quotes = get_realtime_quotes(index_symbols)

    # 构建 lookup map
    quote_map: Dict[str, Any] = {}
    for q in quotes:
        d = q.to_dict() if hasattr(q, "to_dict") else q
        sec_code = str(d.get('sec_code', ''))
        quote_map[sec_code] = d

    items = []
    for code, name in DEFAULT_INDICES:
        item = {"symbol": code, "name": name, "exchange": "INDEX", "market": "index"}
        q = quote_map.get(code)
        if q:
            prev = float(q.get('prev_close', q.get('close', 1)))
            last = float(q.get('last_price', q.get('price', q.get('latest_price', 0))))
            chg = last - prev
            item["_realtime"] = {
                "price": round(last, 2),
                "open": round(float(q.get('open', 0)), 2),
                "high": round(float(q.get('high', q.get('highest', 0))), 2),
                "low": round(float(q.get('low', q.get('lowest', 0))), 2),
                "prev_close": round(prev, 2),
                "change": round(chg, 2),
                "change_pct": round((chg / prev * 100) if prev else 0, 2),
                "volume": int(float(q.get('volume', q.get('turnover_volume', 0)))),
                "amount": float(q.get('amount', q.get('turnover_amount', 0))),
            }
        items.append(item)

    return items


# ============================================================
# 分时图数据
# ============================================================

def get_intraday_data(symbol: str, period: str = "1") -> pd.DataFrame:
    """
    获取分时图/分钟线行情数据（通过新浪K线接口）。

    支持股票、ETF 基金、指数的分钟线数据。

    Args:
        symbol: 标准化后的品种代码（如 000001.SZ, sh600519）
        period: 周期，"1"/"5"/"15"/"30"/"60"（分钟）

    Returns:
        DataFrame，datetime 为索引，列: open, high, low, close, volume, amount
    """
    try:
        if "." in symbol:
            code, exchange = symbol.split(".")
            exchange = exchange.upper()
            if exchange in _FUTURES_EXCHANGES:
                # 期货分时图走 tqsdk
                return _load_intraday_futures(symbol, period)
            # 股票/基金/指数 → 新浪K线
            freq = f"{period}m"
            return _load_kline_sina(symbol, freq, None, None)
        else:
            # 无交易所后缀，尝试推断（默认按上海处理）
            freq = f"{period}m"
            return _load_kline_sina(symbol, freq, None, None)

    except Exception as e:
        logger.warning(f"获取分时图数据失败 {symbol}: {e}")
        return pd.DataFrame()


def _load_intraday_futures(symbol: str, period: str) -> pd.DataFrame:
    """期货分时图数据（通过 tqsdk）"""
    try:
        df = _load_kline_tqsdk(symbol, f"{period}m", None, None)
        if not df.empty:
            return df
    except Exception:
        pass
    return pd.DataFrame()


def get_intraday_dict(symbol: str, period: str = "1") -> Dict[str, Any]:
    """
    获取分时图数据，返回 API 兼容的字典格式。

    Returns:
        {symbol, period, data: [{time, price, volume, avg_price}, ...]}
    """
    df = get_intraday_data(symbol, period)
    if df.empty:
        return {"symbol": symbol, "period": period, "data": []}

    data = []
    for _, row in df.iterrows():
        item = {"price": round(float(row.get('price', 0)), 2)}
        # time 可能是 index 或 column
        time_val = row.get('time', None)
        if time_val is None:
            time_val = row.name if hasattr(row, 'name') else str(_)
        if hasattr(time_val, 'strftime'):
            time_val = time_val.strftime('%H:%M')
        else:
            time_val = str(time_val)
        item["time"] = time_val
        item["volume"] = int(row.get('volume', 0))
        if 'avg_price' in row:
            item["avg_price"] = round(float(row['avg_price']), 2)
        data.append(item)

    return {"symbol": symbol, "period": period, "data": data}


# ============================================================
# K线数据格式化（用于 API 响应）
# ============================================================

def kline_to_records(df: pd.DataFrame, frequency: str,
                     limit: Optional[int] = None,
                     fields: Optional[List[str]] = None) -> List[Dict]:
    """
    将 K线 DataFrame 转为 API 响应格式的记录列表。

    Args:
        df: K线 DataFrame，索引为 datetime
        frequency: K线周期
        limit: 限制返回条数（取最后 N 条）
        fields: 需要返回的字段

    Returns:
        [{timestamp, open, high, low, close, volume, amount, ...}]
    """
    if df.empty:
        return []

    display_df = df.copy()

    # 字段筛选
    if fields:
        available = [f for f in fields if f in display_df.columns]
        if available:
            display_df = display_df[available]

    # 限制条数
    if limit and limit > 0:
        display_df = display_df.tail(limit)

    return display_df.reset_index().to_dict(orient="records")


def _normalize_close_time(df: pd.DataFrame, frequency: str) -> pd.DataFrame:
    """日线及以上周期：时间归一化为收盘时间 15:15:00"""
    if frequency in _DAILY_AND_ABOVE:
        normalized = pd.to_datetime(df.index.date) + pd.Timedelta(hours=15, minutes=15)
        if df.index.tz is not None:
            try:
                normalized = normalized.tz_localize(df.index.tz)
            except Exception:
                pass
        df = df.copy()
        df.index = normalized
        df.index.name = df.index.name or "datetime"
    return df
