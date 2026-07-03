#!/usr/bin/env python3
"""
TqSdk K线数据源（期货）

通过天勤量化(tqsdk)获取期货历史K线数据。每次请求独立创建 TqApi 连接，用完即关，
保持无状态，可安全复用。

依赖:
    pip install tqsdk>=3.10.1

认证:
    需要天勤账号(username+password)，支持模拟盘和实盘。

频率支持:
    tick / 1m / 5m / 15m / 30m / 1h / 2h / 4h / 8h / 12h / 1d

降级提示:
    如未安装 tqsdk 或未配置认证，请使用 akshare/exchange 代替。
"""

from typing import Optional

import re
import pandas as pd

__all__ = ["get_tqsdk_kline", "get_tqsdk_kline_batch"]

# ==================== 工具函数 ====================


def _to_czce_3digit(code: str) -> str:
    """CZCE 合约代码 4位→3位：RM2609 → RM609（去十位年，1位年+2位月）"""
    m = re.match(r'^([A-Za-z]+)(\d+)$', code)
    if not m:
        return code
    prod, digits = m.group(1), m.group(2)
    if len(digits) == 3:
        return code  # 已是3位
    if len(digits) == 4:
        return prod + digits[1:]  # 去十位年
    return code


def _empty_df() -> pd.DataFrame:
    """返回空的标准 OHLCV DataFrame"""
    return pd.DataFrame(
        columns=["open", "high", "low", "close", "volume", "amount"]
    )

# ==================== 安全导入 ====================
try:
    from tqsdk import TqApi, TqAuth, TqSim, TqAccount
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = TqAuth = TqSim = TqAccount = None
    _TQSDK_AVAILABLE = False

# ==================== 频率 → duration_seconds 映射 ====================
_FREQ_DURATION_MAP = {
    "tick": 0,
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "60m": 3600,
    "2h": 7200,
    "4h": 14400,
    "8h": 28800,
    "12h": 43200,
    "1d": 86400,
}

# ==================== 交易所代码映射（期货→tqsdk 交易所名称） ====================
_FUTURES_EXCHANGES = {
    "DCE": "DCE",
    "SHFE": "SHFE",
    "CZCE": "CZCE",
    "CFFEX": "CFFEX",
    "INE": "INE",
    "GFEX": "GFEX",
}


def _to_tqsdk_symbol(symbol: str) -> str:
    """
    将 agiquant 格式的品种代码转为 tqsdk 格式。

    规则:
        - "KQ.m@DCE"     → "KQ.m@DCE"    (连续合约，保持不变)
        - "jm2609.DCE"   → "DCE.jm2609"  (交易所.合约代码)
        - "RM2609.CZCE"  → "CZCE.RM609"  (CZCE用3位数字: 1位年+2位月)
        - "jm2609"       → "jm2609"      (纯代码，不做转换)
    """
    if symbol.startswith("KQ."):
        return symbol
    if "." in symbol:
        parts = symbol.split(".", 1)
        code, exchange = parts[0], parts[1].upper()
        if exchange in _FUTURES_EXCHANGES:
            if exchange == 'CZCE':
                code = _to_czce_3digit(code)
            return f"{exchange}.{code}"
        return symbol
    return symbol


def get_tqsdk_kline(
    symbol: str,
    frequency: str = "1d",
    data_length: int = 3600,
    username: str = "",
    password: str = "",
    sim_mode: bool = True,
    account_id: Optional[str] = None,
) -> pd.DataFrame:
    """
    通过天勤(tqsdk)获取期货历史K线数据。

    每次请求独立创建/关闭 TqApi，无状态，可并发安全调用。

    Args:
        symbol:     合约代码
                    - "jm2609.DCE" / "rb2605.SHFE" / "au2404.INE"
                    - "KQ.m@DCE" (连续合约)
        frequency:  K线周期
                    tick / 1m / 5m / 15m / 30m / 1h / 2h / 4h / 8h / 12h / 1d
        data_length: 获取K线根数 (默认3600)
        username:   天勤账号
        password:   天勤密码
        sim_mode:   True=模拟盘(默认), False=实盘
        account_id: 实盘账户ID (sim_mode=False 时必填)

    Returns:
        pd.DataFrame，datetime索引(北京时间)，包含:
            open/high/low/close/volume/open_interest 等标准列
        失败返回空DataFrame

    Examples:
        >>> # 模拟盘获取日线
        >>> df = get_tqsdk_kline("jm2609.DCE", frequency="1d", data_length=100,
        ...                      username="user", password="pass")

        >>> # 获取5分钟线
        >>> df = get_tqsdk_kline("rb2605.SHFE", frequency="5m", data_length=500,
        ...                      username="user", password="pass")

        >>> # 连续合约日线
        >>> df = get_tqsdk_kline("KQ.m@DCE", frequency="1d", data_length=200,
        ...                      username="user", password="pass")
    """
    if not _TQSDK_AVAILABLE:
        raise RuntimeError(
            "tqsdk 未安装，请执行: pip install tqsdk\n"
            "如不需要 tqsdk，可使用 akshare 或 exchange 数据源代替"
        )

    if not username or not password:
        raise ValueError(
            "tqsdk 需要天勤账号认证，请提供 username 和 password\n"
            "注册地址: https://www.shinnytech.com/tqsdk_professional/"
        )

    # 频率校验
    duration = _FREQ_DURATION_MAP.get(frequency)
    if duration is None:
        supported = list(_FREQ_DURATION_MAP.keys())
        raise ValueError(
            f"tqsdk 不支持的频率: {frequency}，支持: {supported}"
        )

    # 符号转换
    tqsdk_symbol = _to_tqsdk_symbol(symbol)

    api = None
    try:
        # 创建认证
        auth = TqAuth(username, password)

        # 创建 API 实例
        if sim_mode:
            api = TqApi(TqSim(), auth=auth)
        else:
            if not account_id:
                raise ValueError("实盘模式必须提供 account_id")
            api = TqApi(TqAccount(account_id), auth=auth)

        # 获取K线序列
        if duration > 0:
            # get_kline_serial 返回 TqDataFrame（pd.DataFrame 子类）
            klines = api.get_kline_serial(
                tqsdk_symbol,
                duration_seconds=duration,
                data_length=data_length,
            )
            df = klines.copy()
        else:
            # tick 数据
            ticks = api.get_tick_serial(tqsdk_symbol, data_length=data_length)
            df = ticks.copy()

        if df.empty:
            return _empty_df()

        # 过滤掉成交量为0的K线（未开市或无效数据）
        if "volume" in df.columns:
            df = df[df["volume"] > 0]

        if df.empty:
            return _empty_df()

        # 时间转换: tqsdk 返回 UTC 纳秒时间戳 → 北京时间
        df["datetime"] = pd.to_datetime(df["datetime"], unit="ns")
        if df["datetime"].dt.tz is None:
            df["datetime"] = df["datetime"] + pd.Timedelta(hours=8)

        # 列名映射: 统一为标准命名
        _COL_MAP = {"open_oi": "open_interest", "close_oi": "close_interest"}
        df.rename(
            columns={k: v for k, v in _COL_MAP.items() if k in df.columns},
            inplace=True,
        )

        # 设置 datetime 为索引
        df.set_index("datetime", inplace=True)
        df.index.name = "datetime"

        return df

    except Exception as e:
        raise RuntimeError(
            f"tqsdk 获取K线失败 [{symbol} {frequency}]: {e}"
        )
    finally:
        if api:
            try:
                api.close()
            except Exception:
                pass


def get_tqsdk_kline_batch(
    symbols: list,
    frequency: str = "1d",
    data_length: int = 3600,
    username: str = "",
    password: str = "",
    sim_mode: bool = True,
    account_id: Optional[str] = None,
) -> dict:
    """
    批量获取多个期货合约的K线数据。

    使用同一个 TqApi 连接批量订阅，比逐个调用更高效。

    Args:
        symbols:    合约代码列表 ["jm2609.DCE", "rb2605.SHFE", ...]
        frequency:  K线周期
        data_length: 获取K线根数
        username:   天勤账号
        password:   天勤密码
        sim_mode:   True=模拟盘, False=实盘
        account_id: 实盘账户ID

    Returns:
        {symbol: pd.DataFrame} 字典

    Examples:
        >>> dfs = get_tqsdk_kline_batch(
        ...     ["jm2609.DCE", "rb2605.SHFE", "au2404.INE"],
        ...     frequency="1d", data_length=100,
        ...     username="user", password="pass"
        ... )
        >>> for sym, df in dfs.items():
        ...     print(f"{sym}: {len(df)} 行")
    """
    if not _TQSDK_AVAILABLE:
        raise RuntimeError(
            "tqsdk 未安装，请执行: pip install tqsdk"
        )

    if not username or not password:
        raise ValueError("tqsdk 需要天勤账号认证")

    duration = _FREQ_DURATION_MAP.get(frequency)
    if duration is None:
        raise ValueError(f"tqsdk 不支持的频率: {frequency}")

    results = {}
    api = None

    try:
        auth = TqAuth(username, password)
        if sim_mode:
            api = TqApi(TqSim(), auth=auth)
        else:
            if not account_id:
                raise ValueError("实盘模式必须提供 account_id")
            api = TqApi(TqAccount(account_id), auth=auth)

        for symbol in symbols:
            try:
                tqsdk_sym = _to_tqsdk_symbol(symbol)

                if duration > 0:
                    klines = api.get_kline_serial(
                        tqsdk_sym, duration_seconds=duration, data_length=data_length
                    )
                    df = klines.copy()
                else:
                    ticks = api.get_tick_serial(tqsdk_sym, data_length=data_length)
                    df = ticks.copy()

                if df.empty:
                    results[symbol] = _empty_df()
                    continue

                if "volume" in df.columns:
                    df = df[df["volume"] > 0]

                if df.empty:
                    results[symbol] = _empty_df()
                    continue

                df["datetime"] = pd.to_datetime(df["datetime"], unit="ns")
                if df["datetime"].dt.tz is None:
                    df["datetime"] = df["datetime"] + pd.Timedelta(hours=8)

                _COL_MAP = {"open_oi": "open_interest", "close_oi": "close_interest"}
                df.rename(
                    columns={k: v for k, v in _COL_MAP.items() if k in df.columns},
                    inplace=True,
                )

                df.set_index("datetime", inplace=True)
                df.index.name = "datetime"
                results[symbol] = df

            except Exception as e:
                results[symbol] = _empty_df()

        return results

    except Exception as e:
        raise RuntimeError(f"tqsdk 批量获取K线失败: {e}")
    finally:
        if api:
            try:
                api.close()
            except Exception:
                pass
