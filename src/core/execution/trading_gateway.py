#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/trading_gateway.py

"""
统一交易网关

功能：
1. 按品种智能路由到最合适的交易接口
2. 交易接口故障时自动切换备用接口
3. 订单统一管理（下单/撤单/查询）
4. 账户和持仓统一查询

设计原则：
- 对外暴露统一接口（与 BaseExecutor 对齐）
- 内部维护交易接口优先级链和健康状态
- 故障自动切换对调用方完全透明
- 支持同一品种配置多个备用接口

交易接口优先级规则（同市场多接口时自动选择）：
    期货: ctp > tqsdk > myquant > ib > simulated
    股票: xtquant > myquant > tiger > futu > ib > oes > simulated
    基金: xtquant > futu > simulated
"""

import time
import threading
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger


# ==================== 交易接口优先级配置 ====================

TRADING_PRIORITY: Dict[str, List[str]] = {
    "futures": ["ctp", "tqsdk", "myquant", "ib", "simulated"],
    "stock":   ["xtquant", "myquant", "tiger", "futu", "ib", "oes", "simulated"],
    "fund":    ["xtquant", "futu", "simulated"],
    "index":   [],   # 指数不交易
    "option":  ["xtquant", "simulated"],
    "forex":   ["ib", "simulated"],
}


# ==================== 接口状态枚举 ====================

class ConnStatus:
    """连接状态"""
    UNKNOWN = "unknown"
    CONNECTED = "connected"       # 已连接，可交易
    DISCONNECTED = "disconnected" # 断开
    AUTH_FAILED = "auth_failed"   # 认证失败（不可自动恢复）
    ERROR = "error"               # 异常


class OrderStatus:
    """订单状态"""
    PENDING = "pending"         # 待提交
    SUBMITTED = "submitted"     # 已提交
    PARTIAL = "partial"         # 部分成交
    FILLED = "filled"           # 全部成交
    CANCELLED = "cancelled"     # 已撤单
    REJECTED = "rejected"       # 已拒绝
    ERROR = "error"             # 错误


# ==================== 统一交易网关 ====================

class TradingGateway:
    """
    统一交易网关

    用法:
        gw = TradingGateway()

        # 下单（自动选择最优接口）
        order = gw.order("acc_001", "AU2506.SHFE", "limit", 1, 470.50)

        # 撤单
        ok = gw.cancel_order(order["order_id"])

        # 查询持仓
        positions = gw.get_positions()

        # 查询账户
        account = gw.get_account_info()

        # 查询路由状态
        status = gw.get_routing_status()
    """

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if TradingGateway._initialized:
            return
        TradingGateway._initialized = True

        # ---- 执行器实例缓存 ----
        self._executors: Dict[str, BaseExecutor] = {}

        # ---- 接口状态 ----
        self._conn_status: Dict[str, str] = {}       # name → ConnStatus
        self._conn_latency: Dict[str, float] = {}    # name → 最近延迟(ms)
        self._status_lock = threading.Lock()

        # ---- 健康检查 ----
        self._health_interval = 30  # 交易接口健康检查更频繁
        self._health_thread: Optional[threading.Thread] = None
        self._stop_health = False

        # ---- 订单记录（内存缓存，非持久化） ----
        self._orders: Dict[str, Dict] = {}  # order_id → order_info
        self._order_lock = threading.Lock()

        # ---- 接口禁用列表 ----
        self._disabled: set = set()

        self._start_health_check()
        logger.info("统一交易网关初始化完成")

    # ==================== 执行器实例管理 ====================

    def _get_executor(self, name: str) -> Optional[BaseExecutor]:
        """获取或创建执行器实例"""
        if name in self._executors:
            return self._executors[name]

        if name == "simulated":
            return None  # simulated 没有交易执行器

        try:
            from src.core.execution.executor_factory import executor_factory
            executor = executor_factory._get_executor(name)
            if executor:
                self._executors[name] = executor
                with self._status_lock:
                    if name not in self._conn_status:
                        self._conn_status[name] = ConnStatus.UNKNOWN
            return executor
        except Exception as e:
            logger.warning(f"创建交易执行器失败 [{name}]: {e}")
            with self._status_lock:
                self._conn_status[name] = ConnStatus.ERROR
            return None

    # ==================== 品种分类 ====================

    def _classify_symbol(self, symbol: str) -> str:
        """分类品种 → 市场类型"""
        from src.core.data.base_data_source import BaseDataSource
        pure = BaseDataSource.strip_internal_prefix(symbol)

        if symbol.startswith("zs_"):
            return "index"

        if "." in pure:
            exchange = pure.split(".")[1].upper()
            if exchange in {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}:
                return "futures"
            return "stock"

        from src.config.config_center import ConfigCenter
        return ConfigCenter()._get_market_type(symbol)

    # ==================== 接口选择 ====================

    def _select_executor(self, market_type: str, exclude: Optional[List[str]] = None) -> Optional[str]:
        """
        按优先级选择最佳可用交易接口

        Args:
            market_type: 市场类型
            exclude: 已排除的接口

        Returns:
            接口名称，无可用返回 None
        """
        candidates = TRADING_PRIORITY.get(market_type, [])
        exclude = exclude or []

        for name in candidates:
            if name in exclude or name in self._disabled:
                continue

            # simulated 作为兜底
            if name == "simulated":
                return name

            with self._status_lock:
                status = self._conn_status.get(name, ConnStatus.UNKNOWN)

            # 不可自动恢复的状态跳过
            if status == ConnStatus.AUTH_FAILED:
                continue

            # UNKNOWN / DISCONNECTED / ERROR → 尝试连接
            if status in (ConnStatus.UNKNOWN, ConnStatus.DISCONNECTED, ConnStatus.ERROR):
                ok = self._try_connect(name)
                if ok:
                    return name
                continue

            if status == ConnStatus.CONNECTED:
                return name

        # 全部不可用 → 返回 simulated（不执行交易，但需要明确告知）
        return "simulated"

    def _select_with_fallback(self, market_type: str) -> str:
        """选择接口，带排除列表的重试"""
        exclude = []
        for _ in range(2):
            name = self._select_executor(market_type, exclude)
            if name:
                return name
        return "simulated"

    def _try_connect(self, name: str) -> bool:
        """
        尝试连接交易接口

        Returns:
            是否连接成功
        """
        executor = self._get_executor(name)
        if executor is None:
            with self._status_lock:
                self._conn_status[name] = ConnStatus.ERROR
            return False

        try:
            t0 = time.time()
            ok = executor.check_health()
            latency = (time.time() - t0) * 1000

            with self._status_lock:
                if ok:
                    self._conn_status[name] = ConnStatus.CONNECTED
                    self._conn_latency[name] = latency
                else:
                    self._conn_status[name] = ConnStatus.DISCONNECTED

            if ok:
                logger.info(f"交易接口已连接: {name} (latency={latency:.0f}ms)")
            return ok
        except Exception as e:
            logger.debug(f"连接交易接口失败 [{name}]: {e}")
            with self._status_lock:
                self._conn_status[name] = ConnStatus.ERROR
            return False

    # ==================== 健康检查 ====================

    def _health_check_loop(self):
        """后台健康检查循环"""
        while not self._stop_health:
            time.sleep(self._health_interval)
            self._run_health_checks()

    def _run_health_checks(self):
        """执行一轮健康检查"""
        for priorities in TRADING_PRIORITY.values():
            for name in priorities:
                if name == "simulated" or name in self._disabled:
                    continue
                executor = self._get_executor(name)
                if executor is None:
                    continue
                try:
                    t0 = time.time()
                    ok = executor.check_health()
                    latency = (time.time() - t0) * 1000
                    with self._status_lock:
                        self._conn_status[name] = ConnStatus.CONNECTED if ok else ConnStatus.DISCONNECTED
                        self._conn_latency[name] = latency
                except Exception as e:
                    with self._status_lock:
                        self._conn_status[name] = ConnStatus.ERROR

    def _start_health_check(self):
        self._health_thread = threading.Thread(target=self._health_check_loop, daemon=True)
        self._health_thread.start()

    def stop_health_check(self):
        self._stop_health = True
        if self._health_thread:
            self._health_thread.join(timeout=10)

    # ==================== 公共接口：下单 ====================

    def order(self, account: str, symbol: str, order_type: str,
              order_volume: int, price: float = 0.0,
              order_direction: str = "buy",
              strategy_id: str = "") -> Dict:
        """
        下单（自动选择最优交易接口）

        Args:
            account: 账户ID
            symbol: 品种代码
            order_type: 订单类型 ('limit' 限价 / 'market' 市价)
            order_volume: 交易数量（股/手）
            price: 限价单价格（市价单可填0）
            order_direction: 买卖方向 ('buy' / 'sell')
            strategy_id: 策略ID（用于追溯）

        Returns:
            {
                "order_id": str,       # 内部订单ID
                "gateway_order_id": str,  # 网关生成的订单ID
                "status": str,
                "symbol": str,
                "order_type": str,
                "order_volume": int,
                "price": float,
                "executor": str,       # 实际使用的交易接口
                "error": str,
            }
        """
        mkt = self._classify_symbol(symbol)
        if mkt == "index":
            return self._make_order_result(
                status=OrderStatus.REJECTED,
                error="指数不支持交易",
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price)

        executor_name = self._select_with_fallback(mkt)

        if executor_name == "simulated":
            return self._make_order_result(
                status=OrderStatus.REJECTED,
                error="无可用交易接口，所有接口均不可用",
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price,
                executor=executor_name)

        executor = self._get_executor(executor_name)
        if executor is None:
            return self._make_order_result(
                status=OrderStatus.ERROR,
                error=f"交易接口实例创建失败: {executor_name}",
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price,
                executor=executor_name)

        try:
            # 构造带方向的股票代码（如 BUY_AU2506）
            directed_symbol = f"{'BUY' if order_direction == 'buy' else 'SELL'}_{symbol}"
            result = executor.order_stock(account, directed_symbol, order_type,
                                          order_volume, price)
            result["executor"] = executor_name
            result["symbol"] = symbol
            result["order_direction"] = order_direction
            result["strategy_id"] = strategy_id

            # 缓存订单
            with self._order_lock:
                self._orders[result.get("order_id", "")] = result

            logger.info(f"下单成功: {symbol} {order_direction} {order_volume}@{price} "
                       f"via {executor_name} [order_id={result.get('order_id')}]")
            return result
        except Exception as e:
            logger.error(f"下单失败 [{executor_name}]: {e}")

            # 尝试降级
            fallback = self._select_executor(mkt, exclude=[executor_name])
            if fallback and fallback != executor_name and fallback != "simulated":
                logger.info(f"下单降级: {executor_name} → {fallback}")
                fallback_exec = self._get_executor(fallback)
                if fallback_exec:
                    try:
                        result = fallback_exec.order_stock(account, directed_symbol,
                                                           order_type, order_volume, price)
                        result["executor"] = fallback
                        result["symbol"] = symbol
                        with self._order_lock:
                            self._orders[result.get("order_id", "")] = result
                        return result
                    except Exception as e2:
                        logger.error(f"降级下单也失败 [{fallback}]: {e2}")

            return self._make_order_result(
                status=OrderStatus.ERROR,
                error=str(e),
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price,
                executor=executor_name)

    def _make_order_result(self, status: str, error: str = "",
                           **kwargs) -> Dict:
        """构造统一的订单结果"""
        order_id = f"ERR_{int(time.time() * 1000)}"
        return {
            "order_id": order_id,
            "gateway_order_id": order_id,
            "status": status,
            "symbol": kwargs.get("symbol", ""),
            "order_type": kwargs.get("order_type", "limit"),
            "order_volume": kwargs.get("order_volume", 0),
            "price": kwargs.get("price", 0.0),
            "order_direction": kwargs.get("order_direction", ""),
            "executor": kwargs.get("executor", "none"),
            "error": error,
            "timestamp": datetime.now().isoformat(),
        }

    # ==================== 公共接口：撤单 ====================

    def cancel_order(self, order_id: str) -> Dict:
        """
        撤单

        Args:
            order_id: 订单ID

        Returns:
            {"success": bool, "order_id": str, "error": str}
        """
        with self._order_lock:
            order = self._orders.get(order_id, {})

        if not order:
            return {"success": False, "order_id": order_id, "error": "订单不存在"}

        executor_name = order.get("executor", "")
        if not executor_name or executor_name == "simulated":
            with self._order_lock:
                if order_id in self._orders:
                    self._orders[order_id]["status"] = OrderStatus.CANCELLED
            return {"success": True, "order_id": order_id}

        executor = self._get_executor(executor_name)
        if executor is None:
            return {"success": False, "order_id": order_id, "error": f"接口不可用: {executor_name}"}

        try:
            ok = executor.cancel_order(order_id)
            with self._order_lock:
                if order_id in self._orders:
                    self._orders[order_id]["status"] = OrderStatus.CANCELLED if ok else self._orders[order_id].get("status")
            return {"success": bool(ok), "order_id": order_id}
        except Exception as e:
            logger.error(f"撤单失败 [{executor_name}]: {e}")
            return {"success": False, "order_id": order_id, "error": str(e)}

    # ==================== 公共接口：查询 ====================

    def get_positions(self) -> pd.DataFrame:
        """
        获取所有持仓（自动聚合所有可用交易接口）

        Returns:
            pandas.DataFrame: 合并后的持仓数据
        """
        all_positions = []

        # 从所有已连接的接口获取持仓
        with self._status_lock:
            connected = [name for name, status in self._conn_status.items()
                        if status == ConnStatus.CONNECTED]

        for name in connected:
            try:
                executor = self._get_executor(name)
                if executor:
                    df = executor.get_positions()
                    if df is not None and not df.empty:
                        df["executor"] = name
                        all_positions.append(df)
            except Exception as e:
                logger.debug(f"获取持仓失败 [{name}]: {e}")

        if not all_positions:
            return pd.DataFrame()

        return pd.concat(all_positions, ignore_index=True)

    def get_account_info(self) -> Dict[str, Dict]:
        """
        获取所有账户信息

        Returns:
            {executor_name: account_info_dict}
        """
        result = {}
        with self._status_lock:
            connected = [name for name, status in self._conn_status.items()
                        if status == ConnStatus.CONNECTED]

        for name in connected:
            try:
                executor = self._get_executor(name)
                if executor:
                    info = executor.get_account_info()
                    if info:
                        result[name] = info
            except Exception as e:
                logger.debug(f"获取账户信息失败 [{name}]: {e}")

        return result

    def get_order(self, order_id: str) -> Optional[Dict]:
        """查询单个订单"""
        with self._order_lock:
            return self._orders.get(order_id)

    def get_orders(self, symbol: str = "", status: str = "") -> List[Dict]:
        """
        查询订单列表

        Args:
            symbol: 品种代码（空=全部）
            status: 订单状态（空=全部）

        Returns:
            订单列表
        """
        with self._order_lock:
            orders = list(self._orders.values())

        if symbol:
            orders = [o for o in orders if o.get("symbol") == symbol]
        if status:
            orders = [o for o in orders if o.get("status") == status]

        return sorted(orders, key=lambda o: o.get("timestamp", ""), reverse=True)

    # ==================== 查询接口 ====================

    def get_routing_status(self) -> Dict:
        """
        获取当前路由状态

        Returns:
            {
                "executors": {name: {status, latency_ms}},
                "active_routes": {market_type: preferred_executor},
                "orders_count": int
            }
        """
        with self._status_lock:
            executors = {}
            for name, status in self._conn_status.items():
                executors[name] = {
                    "status": status,
                    "latency_ms": self._conn_latency.get(name, -1),
                    "disabled": name in self._disabled,
                }

        active = {}
        for mkt in TRADING_PRIORITY:
            preferred = self._select_executor(mkt)
            active[mkt] = preferred

        with self._order_lock:
            order_count = len(self._orders)

        return {
            "executors": executors,
            "active_routes": active,
            "orders_count": order_count,
            "timestamp": datetime.now().isoformat(),
        }

    def get_available_executors(self, symbol: str) -> List[str]:
        """
        获取指定品种的所有候选交易接口（按优先级排序，含状态）

        Args:
            symbol: 品种代码

        Returns:
            候选接口名称列表
        """
        mkt = self._classify_symbol(symbol)
        return TRADING_PRIORITY.get(mkt, [])

    def disable_executor(self, name: str):
        """禁用指定交易接口"""
        self._disabled.add(name)
        logger.info(f"交易接口已禁用: {name}")

    def enable_executor(self, name: str):
        """启用指定交易接口"""
        self._disabled.discard(name)
        logger.info(f"交易接口已启用: {name}")


# ==================== 全局单例 ====================

trading_gateway = TradingGateway()
