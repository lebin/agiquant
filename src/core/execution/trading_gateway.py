#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/trading_gateway.py

"""
统一交易网关

功能：
1. 按品种+账户模式智能路由到最合适的交易接口
2. 内置仿真账号(account_mode=builtin_sim)始终用内置仿真交易
3. 实盘/外部仿真账号自动选择对应的第三方交易接口配置
4. 支持同一接口类型的多配置共存（如多个CTP配置）
5. 交易接口故障时自动切换备用接口
6. 回测上下文自动拒绝（回测不应走交易网关）

路由规则：
    账户 account_mode='builtin_sim' → builtin（内置仿真，完全本地模拟）
    账户 account_mode='external_sim' → 匹配 external_sim 类型的三方接口配置
    账户 account_mode='real' → 匹配 real 类型的三方接口配置
    backtest=True → 直接拒绝，要求使用回测引擎

设计原则：
- 对外暴露统一接口（与 BaseExecutor 对齐）
- 内部维护交易接口优先级链和健康状态
- 故障自动切换对调用方完全透明
- 支持同一品种配置多个备用接口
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
    "futures": ["ctp", "tqsdk", "myquant", "ib", "builtin"],
    "stock":   ["xtquant", "myquant", "tiger", "futu", "ib", "oes", "builtin"],
    "fund":    ["xtquant", "futu", "builtin"],
    "index":   [],   # 指数不交易
    "option":  ["xtquant", "builtin"],
    "forex":   ["ib", "builtin"],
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

        # ---- 执行器实例缓存 （key: "{executor_type}_{config_id}" 或 executor_type）----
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

        # ---- 内置仿真交易数据（仅内存） ----
        self._sim_accounts: Dict[str, Dict] = {}  # account_id → {balance, positions, orders}
        self._sim_accounts_lock = threading.Lock()

        self._start_health_check()
        logger.info("统一交易网关初始化完成")

    # ==================== 执行器实例管理 ====================

    def _get_executor(self, name: str, config: Dict = None) -> Optional[BaseExecutor]:
        """
        获取或创建执行器实例

        Args:
            name: 执行器类型名称 (ctp/tqsdk/xtquant 等)
            config: 交易接口配置字典（用于创建多配置实例）
        """
        # 生成实例缓存键
        config_id = config.get('id', '') if config else ''
        cache_key = f"{name}_{config_id}" if config_id else name

        if cache_key in self._executors:
            return self._executors[cache_key]

        if name == "builtin":
            return None  # builtin 没有交易执行器，由网关直接处理

        try:
            from src.core.execution.executor_factory import executor_factory

            # 如果提供了配置，使用配置创建实例，否则使用默认方式
            if config:
                executor = executor_factory.create_executor_with_config(name, config)
            else:
                executor = executor_factory._get_executor(name)

            if executor:
                self._executors[cache_key] = executor
                status_key = cache_key
                with self._status_lock:
                    if status_key not in self._conn_status:
                        self._conn_status[status_key] = ConnStatus.UNKNOWN
            return executor
        except Exception as e:
            logger.warning(f"创建交易执行器失败 [{name}/{config_id}]: {e}")
            with self._status_lock:
                self._conn_status[cache_key] = ConnStatus.ERROR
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

    # ==================== 账户模式路由 ====================

    def _get_account_info(self, account_id: str) -> Optional[Dict]:
        """获取资金账户信息（含account_mode）"""
        try:
            from src.core.storage.database import db_manager
            accounts = db_manager.get_all_accounts()
            for acc in accounts:
                if acc['id'] == account_id:
                    return acc
        except Exception as e:
            logger.warning(f"查找账户失败 [{account_id}]: {e}")
        return None

    def _validate_not_backtest(self, account_id: str = None) -> Optional[Dict]:
        """
        验证非回测上下文，返回错误订单或 None
        """
        if account_id and account_id.startswith('backtest_'):
            return self._make_order_result(
                status=OrderStatus.REJECTED,
                error="回测不应使用交易网关，请使用回测引擎(EventDrivenEngine/VectorBTRunner)的模拟订单执行器",
                symbol="", order_type="", order_volume=0, price=0,
                executor="none")

        # 检测调用栈中是否有回测引擎
        import traceback
        for frame_info in traceback.extract_stack():
            if 'backtest' in frame_info.filename.lower() and 'trading_gateway' not in frame_info.filename.lower():
                return self._make_order_result(
                    status=OrderStatus.REJECTED,
                    error="检测到回测调用栈，回测不应使用交易网关",
                    symbol="", order_type="", order_volume=0, price=0,
                    executor="none")
        return None

    def _resolve_executor_for_account(self, account_id: str, market_type: str
                                       ) -> Tuple[Optional[str], Optional[Dict]]:
        """
        根据账户模式解析应使用的交易接口

        Args:
            account_id: 资金账户ID
            market_type: 市场类型

        Returns:
            (executor_name, executor_config_dict) 或 (None, None)
        """
        account = self._get_account_info(account_id)
        if not account:
            return (None, None)

        account_mode = account.get('account_mode', 'builtin_sim')

        # builtin_sim: 始终用内置仿真交易
        if account_mode == 'builtin_sim':
            return ('builtin', None)

        # external_sim / real: 查找对应的交易接口配置
        config_id = account.get('trading_interface_config_id')
        if not config_id:
            return (None, None)

        try:
            from src.core.storage.database import db_manager
            config = db_manager.get_trading_interface_config(config_id)
            if not config:
                return (None, None)

            executor_type = config.get('executor_type', '')
            if not executor_type:
                return (None, None)

            return (executor_type, config)
        except Exception as e:
            logger.warning(f"解析账户交易接口配置失败 [{account_id}]: {e}")
            return (None, None)

    def _ensure_sim_account(self, account_id: str) -> Dict:
        """确保内置仿真账户存在（初始化余额）"""
        with self._sim_accounts_lock:
            if account_id not in self._sim_accounts:
                # 尝试从数据库获取初始资金
                initial_capital = 100000.0
                try:
                    from src.core.storage.database import db_manager
                    acc = db_manager.get_account(account_id)
                    if acc:
                        initial_capital = getattr(acc, 'balance', 100000.0) or 100000.0
                except Exception:
                    pass
                self._sim_accounts[account_id] = {
                    'balance': initial_capital,
                    'available': initial_capital,
                    'frozen': 0.0,
                    'positions': {},  # symbol → {qty, avg_price, current_price}
                    'orders': [],     # order history
                }
                logger.info(f"内置仿真账户初始化: {account_id} (初始资金={initial_capital})")
            return self._sim_accounts[account_id]

    def _execute_builtin_sim(self, account_id: str, symbol: str, order_type: str,
                              order_volume: int, price: float = 0.0,
                              order_direction: str = "buy",
                              strategy_id: str = "") -> Dict:
        """
        内置仿真交易执行器

        完全在内存中模拟交易，不调用任何外部接口。
        支持市价和限价单，自动撮合。
        """
        sim_acc = self._ensure_sim_account(account_id)

        # 计算订单金额
        if price > 0:
            order_value = order_volume * price
        else:
            # 市价单，尝试获取当前行情价格
            try:
                price = self._get_market_price(symbol)
                order_value = order_volume * price
            except Exception:
                price = 1.0
                order_value = order_volume * price

        # 检查资金
        with self._sim_accounts_lock:
            available = sim_acc.get('available', 0)
            if order_value > available:
                return self._make_order_result(
                    status=OrderStatus.REJECTED,
                    error=f"资金不足: 需要{order_value}, 可用{available}",
                    symbol=symbol, order_type=order_type,
                    order_volume=order_volume, price=price,
                    order_direction=order_direction,
                    executor="builtin_sim")

            # 生成订单ID
            order_id = f"SIM_{int(time.time() * 1000)}_{account_id[:8]}"

            # 记录订单，状态为已成交（内置仿真立即成交）
            order_result = {
                "order_id": order_id,
                "gateway_order_id": order_id,
                "status": OrderStatus.FILLED,
                "symbol": symbol,
                "order_type": order_type,
                "order_volume": order_volume,
                "price": price,
                "filled_quantity": order_volume,
                "filled_price": price,
                "order_direction": order_direction,
                "executor": "builtin_sim",
                "account_id": account_id,
                "strategy_id": strategy_id,
                "timestamp": datetime.now().isoformat(),
                "error": "",
            }

            # 更新账户
            sim_acc['available'] -= order_value
            sim_acc['frozen'] += order_value

            # 更新持仓
            pure_symbol = symbol.split('_')[-1] if '_' in symbol else symbol
            pos_key = pure_symbol
            if pos_key not in sim_acc['positions']:
                sim_acc['positions'][pos_key] = {'qty': 0, 'avg_price': 0, 'current_price': price}

            pos = sim_acc['positions'][pos_key]
            if order_direction == 'buy':
                total_cost = pos['qty'] * pos['avg_price'] + order_volume * price
                total_qty = pos['qty'] + order_volume
                pos['avg_price'] = total_cost / total_qty if total_qty > 0 else 0
                pos['qty'] = total_qty
            else:  # sell
                pos['qty'] -= order_volume
                sim_acc['available'] += order_value  # 卖出回笼资金
                sim_acc['frozen'] -= order_value

            pos['current_price'] = price
            sim_acc['orders'].append(order_result)

            # 更新数据库余额
            try:
                from src.core.storage.database import db_manager
                db_manager.update_account_status(account_id, 'active')
            except Exception:
                pass

            logger.info(f"内置仿真成交: {symbol} {order_direction} {order_volume}@{price} "
                       f"[account={account_id}, avail={sim_acc['available']:.2f}]")

        return order_result

    def _get_market_price(self, symbol: str) -> float:
        """获取品种市场价（用于仿真交易参考）"""
        try:
            from src.core.data.market_data_gateway import market_data_gateway
            pure_symbol = symbol.split('_')[-1] if '_' in symbol else symbol
            df = market_data_gateway.get_realtime_snapshot(pure_symbol)
            if df is not None and not df.empty:
                price = df.iloc[0].get('last_price') or df.iloc[0].get('close') or 0
                if price:
                    return float(price)
        except Exception:
            pass
        try:
            from src.core.data.data_source_factory import data_source_factory
            ds = data_source_factory.get_data_source(symbol)
            tick = ds.get_full_tick([symbol])
            if tick and symbol in tick and tick[symbol]:
                return float(tick[symbol].get('last_price', 0) or 0)
        except Exception:
            pass
        return 0.0

    # ==================== 接口选择 ====================

    def _get_priority_list(self, market_type: str) -> List[str]:
        """
        获取交易接口优先级列表，优先从数据库读取持久化配置，回退到硬编码

        Args:
            market_type: 市场类型

        Returns:
            按优先级排序的接口名称列表
        """
        try:
            from src.core.storage.database import db_manager
            db_list = db_manager.get_gateway_priority_lists("trading", market_type, "trade")
            if db_list:
                if "builtin" in db_list:
                    db_list.remove("builtin")
                db_list.append("builtin")
                return db_list
        except Exception:
            pass
        return TRADING_PRIORITY.get(market_type, [])

    def _select_executor(self, market_type: str, exclude: Optional[List[str]] = None) -> Optional[str]:
        """
        按优先级选择最佳可用交易接口

        Args:
            market_type: 市场类型
            exclude: 已排除的接口

        Returns:
            接口名称，无可用返回 None
        """
        candidates = self._get_priority_list(market_type)
        exclude = exclude or []

        for name in candidates:
            if name in exclude or name in self._disabled:
                continue

            # builtin 作为兜底
            if name == "builtin":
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

        # 全部不可用 → 返回 builtin（不执行交易，但需要明确告知）
        return "builtin"

    def _select_with_fallback(self, market_type: str) -> str:
        """选择接口，带排除列表的重试"""
        exclude = []
        for _ in range(2):
            name = self._select_executor(market_type, exclude)
            if name:
                return name
        return "builtin"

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
                if name == "builtin" or name in self._disabled:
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
        下单（根据账户模式自动选择最优交易接口）

        路由规则:
            account_mode='builtin_sim' → 内置仿真交易（完全本地模拟）
            account_mode='external_sim' → 外部仿真接口（如SimNow CTP）
            account_mode='real' → 实盘交易接口

        Args:
            account: 账户ID（资金账户ID）
            symbol: 品种代码
            order_type: 订单类型 ('limit' 限价 / 'market' 市价)
            order_volume: 交易数量（股/手）
            price: 限价单价格（市价单可填0）
            order_direction: 买卖方向 ('buy' / 'sell')
            strategy_id: 策略ID（用于追溯）

        Returns:
            {
                "order_id": str,
                "gateway_order_id": str,
                "status": str,
                "symbol": str,
                "order_type": str,
                "order_volume": int,
                "price": float,
                "executor": str,       # 实际使用的交易接口（或 builtin_sim）
                "error": str,
            }
        """
        # 回测上下文拒绝
        reject = self._validate_not_backtest(account)
        if reject:
            return reject

        mkt = self._classify_symbol(symbol)
        if mkt == "index":
            return self._make_order_result(
                status=OrderStatus.REJECTED,
                error="指数不支持交易",
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price)

        # 根据账户模式解析交易接口
        executor_name, executor_config = self._resolve_executor_for_account(account, mkt)

        # builtin_sim：内置仿真交易
        if executor_name == 'builtin' or executor_name is None:
            if executor_config is None:
                # 无法解析配置，检查是否是内置仿真账户
                account_info = self._get_account_info(account)
                if account_info and account_info.get('account_mode', '') == 'builtin_sim':
                    return self._execute_builtin_sim(
                        account, symbol, order_type, order_volume,
                        price, order_direction, strategy_id)
                elif not account_info:
                    # 账户不存在，回退到内置仿真（创建临时账户）
                    logger.warning(f"账户不存在 [{account}]，使用内置仿真交易")
                    return self._execute_builtin_sim(
                        account, symbol, order_type, order_volume,
                        price, order_direction, strategy_id)
                # 无接口配置且不是内置仿真
                return self._make_order_result(
                    status=OrderStatus.REJECTED,
                    error=f"账户 [{account}] 未配置交易接口或交易接口无效",
                    symbol=symbol, order_type=order_type,
                    order_volume=order_volume, price=price,
                    order_direction=order_direction,
                    executor="none")

        # external_sim / real：使用第三方交易接口
        executor = self._get_executor(executor_name, executor_config)
        if executor is None:
            return self._make_order_result(
                status=OrderStatus.ERROR,
                error=f"交易接口实例创建失败: {executor_name} (config={executor_config.get('config_name', '')})",
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price,
                order_direction=order_direction,
                executor=executor_name)

        try:
            # 构造带方向的股票代码（如 BUY_AU2506）
            directed_symbol = f"{'BUY' if order_direction == 'buy' else 'SELL'}_{symbol}"
            result = executor.order_stock(account, directed_symbol, order_type,
                                          order_volume, price)
            result["executor"] = executor_name
            result["acc_mode"] = executor_config.get('account_mode', '') if executor_config else ''
            result["config_name"] = executor_config.get('config_name', '') if executor_config else ''
            result["symbol"] = symbol
            result["order_direction"] = order_direction
            result["strategy_id"] = strategy_id

            # 缓存订单
            with self._order_lock:
                self._orders[result.get("order_id", "")] = result

            logger.info(f"下单成功: {symbol} {order_direction} {order_volume}@{price} "
                       f"via {executor_name} [{result.get('config_name', '')}] "
                       f"[order_id={result.get('order_id')}]")
            return result
        except Exception as e:
            logger.error(f"下单失败 [{executor_name}]: {e}")

            # 尝试降级（仅第三方接口间降级，不回退到builtin_sim）
            fallback_name = self._select_executor(mkt, exclude=[executor_name])
            if fallback_name and fallback_name != executor_name and fallback_name != "builtin":
                logger.info(f"下单降级: {executor_name} → {fallback_name}")
                # 查找同类型的备用配置
                fallback_config = self._find_fallback_config(executor_name, executor_config)
                if fallback_config:
                    fallback_exec = self._get_executor(fallback_name, fallback_config)
                else:
                    fallback_exec = self._get_executor(fallback_name)

                if fallback_exec:
                    try:
                        directed_symbol = f"{'BUY' if order_direction == 'buy' else 'SELL'}_{symbol}"
                        result = fallback_exec.order_stock(account, directed_symbol,
                                                           order_type, order_volume, price)
                        result["executor"] = fallback_name
                        result["symbol"] = symbol
                        with self._order_lock:
                            self._orders[result.get("order_id", "")] = result
                        return result
                    except Exception as e2:
                        logger.error(f"降级下单也失败 [{fallback_name}]: {e2}")

            return self._make_order_result(
                status=OrderStatus.ERROR,
                error=str(e),
                symbol=symbol, order_type=order_type,
                order_volume=order_volume, price=price,
                order_direction=order_direction,
                executor=executor_name)

    def _find_fallback_config(self, current_executor: str,
                               current_config: Dict = None) -> Optional[Dict]:
        """查找同类型的备用交易接口配置"""
        if not current_config:
            return None
        try:
            from src.core.storage.database import db_manager
            configs = db_manager.list_trading_interface_configs(
                executor_type=current_executor,
                account_mode=current_config.get('account_mode', ''),
                is_enabled=True,
            )
            current_id = current_config.get('id', -1)
            for cfg in configs:
                if cfg['id'] != current_id and cfg.get('is_enabled'):
                    return cfg
        except Exception as e:
            logger.debug(f"查找备用配置失败: {e}")
        return None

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
        if not executor_name or executor_name == "builtin":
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
        all_mkts = set(list(TRADING_PRIORITY.keys()))
        for mkt in all_mkts:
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
