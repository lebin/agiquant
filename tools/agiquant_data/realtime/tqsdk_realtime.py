#!/usr/bin/env python3
"""
TqSdk 实时行情数据源（期货）

通过天勤量化(tqsdk)获取期货实时行情（全合约）。

依赖:
    pip install tqsdk>=3.10.1

认证:
    需要天勤账号(username+password)，支持模拟盘和实盘。

特点:
    - 持久连接可选（reuse_api=True 时复用连接）
    - 批量获取高效（一次 wait_update 刷新所有订阅）
    - 返回字段完整（盘口/持仓/结算价等）
"""

import re
import time
from typing import Dict, List, Optional

from agiquant_data.models import Quote

__all__ = [
    "get_tqsdk_realtime",
    "get_tqsdk_realtime_batch",
    "TqSdkRealtimeClient",
]

# ==================== 安全导入 ====================
try:
    from tqsdk import TqApi, TqAuth, TqSim, TqAccount
    _TQSDK_AVAILABLE = True
except ImportError:
    TqApi = TqAuth = TqSim = TqAccount = None
    _TQSDK_AVAILABLE = False

# ==================== 交易所映射 ====================
_FUTURES_EXCHANGES = {"DCE", "SHFE", "CZCE", "CFFEX", "INE", "GFEX"}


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


def _to_tqsdk_symbol(symbol: str) -> str:
    """agiquant 格式 → tqsdk 格式"""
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


def _parse_quote_to_model(quote, symbol: str) -> Optional[Quote]:
    """将 tqsdk Quote 对象转为 agiquant_data Quote 模型"""
    if quote is None:
        return None

    try:
        # tqsdk Quote 对象属性
        last_price = float(getattr(quote, "last_price", 0) or 0)
        bid_price = float(getattr(quote, "bid_price1", 0) or 0)
        ask_price = float(getattr(quote, "ask_price1", 0) or 0)
        pre_close = float(getattr(quote, "pre_close", 0) or 0)
        pre_settlement = float(getattr(quote, "pre_settlement", 0) or 0)

        change_pct = 0.0
        base = pre_settlement if pre_settlement else pre_close
        if base and base != 0 and last_price:
            change_pct = (last_price - base) / base * 100

        timestamp = getattr(quote, "datetime", "")
        if hasattr(timestamp, "isoformat"):
            timestamp = timestamp.isoformat()
        elif hasattr(timestamp, "__str__"):
            timestamp = str(timestamp)

        # 时间戳解析（支持多种格式，不使用 dateutil 依赖）
        from datetime import datetime as dt
        ts_dt = dt.now()
        if timestamp:
            try:
                # 尝试 ISO 格式解析
                ts_str = str(timestamp).replace("T", " ").split(".")[0]
                if " " in ts_str:
                    ts_dt = dt.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
                else:
                    ts_dt = dt.strptime(ts_str, "%Y-%m-%d")
            except Exception:
                ts_dt = dt.now()

        return Quote(
            symbol=symbol,
            name=str(getattr(quote, "instrument_name", "") or ""),
            market="future",
            exchange=symbol.split(".")[-1].upper() if "." in symbol else "",
            open=float(getattr(quote, "open", 0) or 0),
            high=float(getattr(quote, "highest", 0) or 0),
            low=float(getattr(quote, "lowest", 0) or 0),
            close=float(getattr(quote, "close", 0) or 0),
            last_price=last_price,
            volume=float(int(getattr(quote, "volume", 0) or 0)),
            amount=float(int(getattr(quote, "amount", 0) or 0)),
            pre_close=pre_close,
            change_pct=round(change_pct, 4),
            open_interest=float(int(getattr(quote, "open_interest", 0) or 0)),
            bid_price=bid_price,
            ask_price=ask_price,
            timestamp=ts_dt,
        )
    except Exception:
        return None


def get_tqsdk_realtime(
    symbols: List[str],
    username: str = "",
    password: str = "",
    sim_mode: bool = True,
    account_id: Optional[str] = None,
    timeout: float = 5.0,
) -> Dict[str, Optional[Quote]]:
    """
    通过天勤获取期货实时行情（每次请求独立连接）。

    Args:
        symbols:    合约代码列表
                    ["jm2609.DCE", "rb2605.SHFE", "au2404.INE"]
                    支持 KQ.m@DCE 连续合约格式
        username:   天勤账号
        password:   天勤密码
        sim_mode:   模拟盘=True, 实盘=False
        account_id: 实盘账户ID
        timeout:    等待行情数据的超时秒数

    Returns:
        {symbol: Quote} 字典，获取失败时为 None

    Examples:
        >>> quotes = get_tqsdk_realtime(
        ...     ["jm2609.DCE", "rb2605.SHFE"],
        ...     username="user", password="pass"
        ... )
        >>> for sym, q in quotes.items():
        ...     if q:
        ...         print(f"{sym}: {q.last_price}, 持仓: {q.open_interest}")
    """
    if not _TQSDK_AVAILABLE:
        raise RuntimeError(
            "tqsdk 未安装，请执行: pip install tqsdk\n"
            "如不需要 tqsdk，可使用 sina 数据源代替 (get_future_realtime)"
        )

    if not username or not password:
        raise ValueError(
            "tqsdk 需要天勤账号认证，请提供 username 和 password"
        )

    api = None
    try:
        auth = TqAuth(username, password)
        if sim_mode:
            api = TqApi(TqSim(), auth=auth)
        else:
            if not account_id:
                raise ValueError("实盘模式必须提供 account_id")
            api = TqApi(TqAccount(account_id), auth=auth)

        # 批量订阅行情
        tqsdk_symbols = [_to_tqsdk_symbol(s) for s in symbols]
        quotes = api.get_quote_list(tqsdk_symbols)

        # 等待行情数据到达
        api.wait_update(deadline=time.time() + timeout)

        # 解析结果
        result = {}
        for i, symbol in enumerate(symbols):
            tqsdk_sym = tqsdk_symbols[i]
            quote = quotes.get(tqsdk_sym)
            result[symbol] = _parse_quote_to_model(quote, symbol)

        return result

    except Exception as e:
        raise RuntimeError(f"tqsdk 获取实时行情失败: {e}")
    finally:
        if api:
            try:
                api.close()
            except Exception:
                pass


def get_tqsdk_realtime_batch(
    symbols_list: List[List[str]],
    username: str = "",
    password: str = "",
    sim_mode: bool = True,
    account_id: Optional[str] = None,
    timeout: float = 5.0,
) -> List[Dict[str, Optional[Quote]]]:
    """
    批量获取多组期货实时行情（共用同一个连接）。

    Args:
        symbols_list: 多组合约列表
        username:     天勤账号
        password:     天勤密码
        sim_mode:     模拟盘
        account_id:   实盘账户ID
        timeout:      超时秒数

    Returns:
        每组结果的列表 [ {symbol: Quote}, ... ]

    Examples:
        >>> batches = get_tqsdk_realtime_batch(
        ...     [["jm2609.DCE"], ["rb2605.SHFE", "au2404.INE"]],
        ...     username="user", password="pass"
        ... )
    """
    results = []
    for symbols in symbols_list:
        result = get_tqsdk_realtime(
            symbols, username, password, sim_mode, account_id, timeout,
        )
        results.append(result)
    return results


# ==================== 持久连接客户端（适合多次轮询场景） ====================


class TqSdkRealtimeClient:
    """
    TqSdk 持久连接实时行情客户端。

    适合需要持续轮询实时行情的场景（如盯盘、策略运行），
    建立一次连接后反复调用 get_quotes()，无需每次重新认证。

    使用完务必调用 close() 释放连接。

    Examples:
        >>> # 场景1: 简单轮询
        >>> client = TqSdkRealtimeClient(username="user", password="pass")
        >>> subscriptions = ["jm2609.DCE", "rb2605.SHFE"]
        >>> for _ in range(10):
        ...     quotes = client.get_quotes(subscriptions)
        ...     for sym, q in quotes.items():
        ...         if q:
        ...             print(f"{sym}: {q.last_price}")
        ...     time.sleep(1)
        >>> client.close()

        >>> # 场景2: 上下文管理器
        >>> with TqSdkRealtimeClient("user", "pass") as client:
        ...     quotes = client.get_quotes(["au2404.INE"])
    """

    def __init__(
        self,
        username: str = "",
        password: str = "",
        sim_mode: bool = True,
        account_id: Optional[str] = None,
    ):
        if not _TQSDK_AVAILABLE:
            raise RuntimeError(
                "tqsdk 未安装，请执行: pip install tqsdk\n"
            )

        if not username or not password:
            raise ValueError("tqsdk 需要天勤账号认证")

        self.username = username
        self.password = password
        self.sim_mode = sim_mode
        self.account_id = account_id
        self._api: Optional[TqApi] = None
        self._connected = False

    def _connect(self):
        """建立连接（懒加载）"""
        if self._connected:
            return

        auth = TqAuth(self.username, self.password)
        if self.sim_mode:
            self._api = TqApi(TqSim(), auth=auth)
        else:
            if not self.account_id:
                raise ValueError("实盘模式必须提供 account_id")
            self._api = TqApi(TqAccount(self.account_id), auth=auth)

        self._connected = True

    def get_quotes(
        self,
        symbols: List[str],
        timeout: float = 5.0,
    ) -> Dict[str, Optional[Quote]]:
        """
        获取实时行情（复用已有连接）。

        Args:
            symbols: 合约代码列表
            timeout: 等待数据超时秒数

        Returns:
            {symbol: Quote} 字典
        """
        self._connect()

        tqsdk_symbols = [_to_tqsdk_symbol(s) for s in symbols]
        quotes = self._api.get_quote_list(tqsdk_symbols)

        self._api.wait_update(deadline=time.time() + timeout)

        result = {}
        for i, symbol in enumerate(symbols):
            tqsdk_sym = tqsdk_symbols[i]
            result[symbol] = _parse_quote_to_model(quotes.get(tqsdk_sym), symbol)

        return result

    def close(self):
        """关闭连接"""
        if self._api:
            try:
                self._api.close()
            except Exception:
                pass
            self._api = None
            self._connected = False

    def __enter__(self):
        self._connect()
        return self

    def __exit__(self, *args):
        self.close()

    @property
    def is_connected(self) -> bool:
        return self._connected
