#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/market_data_gateway.py

"""
统一行情网关

功能：
1. 按品种智能路由到最合适的数据源
2. 数据源故障时自动切换备用数据源
3. 实时行情支持多数据源聚合与去重
4. 历史数据支持多数据源互补回填

设计原则：
- 对外暴露统一接口（与 BaseDataSource 对齐）
- 内部维护数据源优先级链和健康状态
- 对调用方完全透明，无需关心底层数据源切换
- 轻量级，无额外持久化依赖

数据源优先级规则（同市场多源时自动选择）：
    期货(实时): 新浪实盘 > ctp > tqsdk > tickflow > akshare > tushare > builtin
    期货(历史): tqsdk > ctp > myquant > joinquant > ricequant > akshare > tushare > builtin
    股票(实时): 腾讯实盘 > xtquant > tickflow > akshare > tushare > myquant > builtin
    股票(历史): xtquant > myquant > joinquant > ricequant > akshare > tushare > builtin
    指数(实时): 搜狐实盘 > xtquant > akshare > builtin
    指数(历史): xtquant > akshare > builtin
"""

import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd

from src.core.data.base_data_source import BaseDataSource
from src.core.data.quotation import Quotation, ZERO
from src.core.utils.logger import logger


# ==================== 数据源优先级配置 ====================

# 实时行情优先级（越靠前越优先）
# 期货默认用新浪，股票默认用腾讯，指数默认用搜狐
REALTIME_PRIORITY: Dict[str, List[str]] = {
    "futures": ["sina", "ctp", "tqsdk", "tickflow", "akshare", "tushare", "builtin"],
    "stock":   ["tencent", "xtquant", "tickflow", "akshare", "tushare", "myquant", "builtin"],
    "fund":    ["tencent", "xtquant", "tickflow", "akshare", "tushare", "futu", "builtin"],
    "index":   ["sohu", "xtquant", "akshare", "builtin"],
    "option":  ["xtquant", "tickflow", "akshare", "builtin"],
}

# 历史数据优先级
HISTORY_PRIORITY: Dict[str, List[str]] = {
    "futures": ["tqsdk", "ctp", "myquant", "joinquant", "ricequant", "akshare", "tushare", "builtin"],
    "stock":   ["xtquant", "myquant", "joinquant", "ricequant", "akshare", "tushare", "builtin"],
    "fund":    ["xtquant", "myquant", "joinquant", "ricequant", "akshare", "tushare", "futu", "builtin"],
    "index":   ["xtquant", "akshare", "builtin"],
    "option":  ["xtquant", "builtin"],
}


# ==================== 数据源状态枚举 ====================

class SourceStatus:
    """数据源状态"""
    UNKNOWN = "unknown"       # 未探测
    HEALTHY = "healthy"       # 健康可用
    DEGRADED = "degraded"     # 降级（部分功能不可用，如实时断开但历史可用）
    UNAVAILABLE = "unavailable"  # 不可用
    DISABLED = "disabled"     # 已禁用


# ==================== 统一行情网关 ====================

class MarketDataGateway:
    """
    统一行情网关

    用法:
        gw = MarketDataGateway()

        # 获取实时行情（自动选择最优数据源）
        quotes = gw.get_full_tick(["AU2506.SHFE", "rb2510.SHFE"])
        quotes = gw.get_full_tick(["000001.SZ", "600010.SH"])

        # 获取历史数据（自动选择最优数据源）
        df = gw.get_history("AU2506.SHFE", "1d", "2025-01-01", "2025-12-31")

        # 查询当前路由状态
        status = gw.get_routing_status()
    """

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if MarketDataGateway._initialized:
            return
        MarketDataGateway._initialized = True

        # ---- 数据源实例缓存（懒加载） ----
        self._sources: Dict[str, BaseDataSource] = {}

        # ---- 数据源状态 ----
        self._source_status: Dict[str, str] = {}        # name → SourceStatus
        self._source_latency: Dict[str, float] = {}     # name → 最近延迟(ms)
        self._status_lock = threading.Lock()

        # ---- 健康检查 ----
        self._health_check_interval = 86400  # 秒 (24h，避免频繁扫描阻塞)
        self._health_thread: Optional[threading.Thread] = None
        self._stop_health = False

        # ---- 降级记录 ----
        self._degraded_at: Dict[str, float] = {}  # name → 降级时间戳

        # 启动后台健康检查（通过环境变量 ENABLE_HEALTH_CHECK=1 控制）
        if os.getenv("ENABLE_HEALTH_CHECK", "0") == "1":
            self._start_health_check()
        else:
            logger.info("健康检查已禁用（设置 ENABLE_HEALTH_CHECK=1 启用）")

        logger.info("统一行情网关初始化完成")

    # ==================== 数据源实例管理 ====================

    def _get_source(self, name: str) -> Optional[BaseDataSource]:
        """获取或创建数据源实例"""
        if name in self._sources:
            return self._sources[name]

        # 映射到实际适配器名称
        adapter_name = self._resolve_adapter_name(name)
        if not adapter_name:
            return None

        try:
            from src.core.data.data_source_factory import data_source_factory
            source = data_source_factory._get_source(adapter_name)
            if source:
                self._sources[name] = source
                # 标记为未知，等待健康检查
                with self._status_lock:
                    if name not in self._source_status:
                        self._source_status[name] = SourceStatus.UNKNOWN
            return source
        except Exception as e:
            logger.warning(f"创建数据源实例失败 [{name}]: {e}")
            with self._status_lock:
                self._source_status[name] = SourceStatus.UNAVAILABLE
            return None

    def _resolve_adapter_name(self, gateway_name: str) -> Optional[str]:
        """
        将网关内部名称映射到 DataSourceFactory 注册名

        网关名称 → 工厂名称
        sina      → 不需要工厂（直接用 sina_utils）
        sohu      → 不需要工厂（直接用 sohu_utils）
        tencent   → 不需要工厂（直接用 tencent_utils）
        其他       → 同工厂名
        """
        native_names = {"sina", "sohu", "tencent"}
        if gateway_name in native_names:
            return None  # 原生实现，不需要工厂
        return gateway_name

    def _is_native_source(self, name: str) -> bool:
        """判断是否为原生实现（非适配器）"""
        return name in {"sina", "sohu", "tencent"}

    # ==================== 健康检查 ====================

    def check_source_health(self, source_name: str) -> Tuple[bool, float]:
        """
        检查指定数据源健康状态

        Returns:
            (is_healthy, latency_ms)
        """
        if self._is_native_source(source_name):
            return self._check_native_health(source_name)

        source = self._get_source(source_name)
        if source is None:
            return False, -1

        try:
            t0 = time.time()
            ok = source.check_health()
            latency = (time.time() - t0) * 1000
            return bool(ok), latency
        except Exception as e:
            logger.debug(f"健康检查异常 [{source_name}]: {e}")
            return False, -1

    def _check_native_health(self, name: str) -> Tuple[bool, float]:
        """检查原生实现的健康状态（简单 HTTP 探测，使用 urllib 避免 requests 兼容问题）"""
        from urllib import request as urllib_request
        urls = {
            "sina": ("http://hq.sinajs.cn/list=nf_AU2506", {"Referer": "https://finance.sina.com.cn/"}),
            "sohu": ("https://q.stock.sohu.com/zs/zs-2.html", {}),
            "tencent": ("https://web.sqt.gtimg.cn/utf8/q=sh000001?r=0.1", {}),
        }
        if name not in urls:
            return False, -1

        url, headers = urls[name]
        try:
            t0 = time.time()
            req = urllib_request.Request(url, headers=headers)
            with urllib_request.urlopen(req, timeout=5) as resp:
                latency = (time.time() - t0) * 1000
                return resp.status == 200, latency
        except Exception:
            return False, -1

    def _health_check_loop(self):
        """后台健康检查循环"""
        while not self._stop_health:
            time.sleep(self._health_check_interval)
            self._run_health_checks()

    def _run_health_checks(self):
        """执行一轮全量健康检查"""
        all_source_names = set()

        # 收集所有可能的数据源
        for priorities in list(REALTIME_PRIORITY.values()) + list(HISTORY_PRIORITY.values()):
            for name in priorities:
                all_source_names.add(name)

        for name in all_source_names:
            ok, latency = self.check_source_health(name)
            with self._status_lock:
                if ok:
                    self._source_status[name] = SourceStatus.HEALTHY
                    self._source_latency[name] = latency
                    if name in self._degraded_at:
                        del self._degraded_at[name]
                        logger.info(f"数据源恢复: {name} (latency={latency:.0f}ms)")
                else:
                    if self._source_status.get(name) == SourceStatus.HEALTHY:
                        self._degraded_at[name] = time.time()
                        logger.warning(f"数据源降级: {name}")
                    self._source_status[name] = SourceStatus.UNAVAILABLE

    def _start_health_check(self):
        """启动后台健康检查线程"""
        self._health_thread = threading.Thread(target=self._health_check_loop, daemon=True)
        self._health_thread.start()

    def stop_health_check(self):
        """停止健康检查"""
        self._stop_health = True
        if self._health_thread:
            self._health_thread.join(timeout=10)

    # ==================== 品种分类 ====================

    def _classify_symbol(self, symbol: str) -> Tuple[str, str]:
        """
        分类品种，返回 (market_type, pure_symbol)

        Returns:
            ("futures", "AU2506") / ("stock", "000001") / ("index", "000001") / ...
        """
        pure = BaseDataSource.strip_internal_prefix(symbol)

        # 指数（内部前缀 zs_）
        if symbol.startswith("zs_"):
            return "index", pure

        # 带交易所后缀
        if "." in pure:
            parts = pure.split(".")
            code, exchange = parts[0], parts[1].upper()
            futures_exchanges = {"SHFE", "DCE", "CZCE", "CFFEX", "INE", "GFEX"}
            if exchange in futures_exchanges:
                return "futures", pure
            return "stock", pure

        # 纯代码：通过 symbol_manager 和 futures_config 判断
        from src.config.config_center import ConfigCenter
        market = ConfigCenter()._get_market_type(symbol)
        return market, symbol

    # ==================== 数据源选择 ====================

    def _get_priority_list(self, market_type: str, is_realtime: bool = True) -> List[str]:
        """
        获取优先级列表，优先从数据库读取持久化配置，回退到硬编码

        Args:
            market_type: 市场类型
            is_realtime: True=实时行情, False=历史数据

        Returns:
            按优先级排序的数据源名称列表
        """
        try:
            from src.core.storage.database import db_manager
            usage = "realtime" if is_realtime else "history"
            db_list = db_manager.get_gateway_priority_lists("market_data", market_type, usage)
            if db_list:
                # 确保 builtin 始终在末尾兜底
                if "builtin" in db_list:
                    db_list.remove("builtin")
                db_list.append("builtin")
                return db_list
        except Exception:
            pass

        # 回退到硬编码
        priorities = REALTIME_PRIORITY if is_realtime else HISTORY_PRIORITY
        return priorities.get(market_type, ["builtin"])

    def _select_source(self, market_type: str, is_realtime: bool = True,
                        exclude: Optional[List[str]] = None) -> Optional[str]:
        """
        按优先级选择最佳可用数据源

        Args:
            market_type: 市场类型 (futures/stock/fund/index/option)
            is_realtime: True=实时行情, False=历史数据
            exclude: 已排除的数据源列表（避免重复选择故障源）

        Returns:
            数据源名称，无可用返回 None
        """
        candidates = self._get_priority_list(market_type, is_realtime)
        exclude = exclude or []

        for name in candidates:
            if name in exclude:
                continue

            with self._status_lock:
                status = self._source_status.get(name, SourceStatus.UNKNOWN)

            if status == SourceStatus.DISABLED:
                continue

            # UNKNOWN → 尝试探测
            if status in (SourceStatus.UNKNOWN, SourceStatus.DEGRADED):
                # 原生源（sina/sohu/tencent）不健康检查，避免阻塞
                #   实际请求带有自己的 timeout，不可用会自然失败
                if self._is_native_source(name):
                    return name
                ok, _ = self.check_source_health(name)
                with self._status_lock:
                    self._source_status[name] = SourceStatus.HEALTHY if ok else SourceStatus.UNAVAILABLE
                if ok:
                    return name
                continue

            if status == SourceStatus.HEALTHY:
                return name

        return None

    def _select_with_fallback(self, market_type: str, is_realtime: bool = True) -> str:
        """
        选择数据源，带排除列表的重试逻辑
        """
        exclude = []
        for _ in range(3):  # 最多尝试3次
            src = self._select_source(market_type, is_realtime, exclude)
            if src:
                return src
            # 所有源都不可用，默认 builtin
            break
        return "builtin"

    # ==================== 公共接口 ====================

    def get_full_tick(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        获取实时行情（自动选择最优数据源）

        实现策略：
        - 按品种分组（同市场类型）
        - 每组选择最优数据源
        - 原生数据源（sina/sohu/tencent）走专用路径
        - 适配器数据源走统一接口

        Args:
            symbols: 品种代码列表

        Returns:
            {symbol: {last_price, open, highest, ...}}
        """
        if not symbols:
            return {}

        # 按市场类型分组
        groups: Dict[str, List[str]] = {}
        symbol_types: Dict[str, str] = {}
        for sym in symbols:
            mkt, pure = self._classify_symbol(sym)
            groups.setdefault(mkt, []).append(sym)
            symbol_types[sym] = mkt

        results = {}
        for mkt, syms in groups.items():
            src_name = self._select_with_fallback(mkt, is_realtime=True)
            logger.debug(f"实时行情: {mkt} → {src_name} ({len(syms)} symbols)")

            try:
                if src_name == "sina":
                    tick = self._get_tick_via_sina(syms, mkt)
                elif src_name == "sohu":
                    tick = self._get_tick_via_sohu(syms)
                elif src_name == "tencent":
                    tick = self._get_tick_via_tencent(syms)
                else:
                    tick = self._get_tick_via_adapter(src_name, syms)
                results.update(tick)
            except Exception as e:
                logger.error(f"获取实时行情失败 [{src_name}]: {e}")
                # 降级到 builtin
                try:
                    tick = self._get_tick_via_adapter("builtin", syms)
                    results.update(tick)
                except Exception:
                    pass

        return results

    def get_history(self, symbol: str, frequency: str = "1d",
                    start_time: Optional[str] = None,
                    end_time: Optional[str] = None,
                    fields: Optional[List[str]] = None) -> pd.DataFrame:
        """
        获取历史K线数据（自动选择最优数据源）

        Args:
            symbol: 品种代码
            frequency: K线周期
            start_time: 开始时间
            end_time: 结束时间
            fields: 需要返回的字段

        Returns:
            pandas.DataFrame
        """
        mkt, _ = self._classify_symbol(symbol)
        src_name = self._select_with_fallback(mkt, is_realtime=False)
        logger.debug(f"历史数据: {symbol}({mkt}) → {src_name}")

        try:
            source = self._get_source(src_name)
            if source is None:
                raise RuntimeError(f"数据源不可用: {src_name}")

            return source.get_history(symbol, frequency, start_time, end_time, fields)
        except Exception as e:
            logger.error(f"获取历史数据失败 [{src_name}]: {e}")
            # 降级
            fallback = self._select_source(mkt, is_realtime=False, exclude=[src_name])
            if fallback and fallback != src_name:
                logger.info(f"历史数据降级: {src_name} → {fallback}")
                source = self._get_source(fallback)
                if source:
                    return source.get_history(symbol, frequency, start_time, end_time, fields)
            return pd.DataFrame()

    def get_history_multi_source(self, symbol: str, frequency: str = "1d",
                                  start_time: Optional[str] = None,
                                  end_time: Optional[str] = None,
                                  max_sources: int = 3) -> pd.DataFrame:
        """
        多数据源互补获取历史数据

        当主数据源数据不全时，自动从备用数据源补充缺失日期。

        Args:
            symbol: 品种代码
            frequency: K线周期
            start_time: 开始时间
            end_time: 结束时间
            max_sources: 最多尝试几个数据源

        Returns:
            合并去重后的 DataFrame
        """
        mkt, _ = self._classify_symbol(symbol)
        priorities = self._get_priority_list(mkt, is_realtime=False)
        used_sources = []
        dfs = []

        for src_name in priorities[:max_sources]:
            try:
                source = self._get_source(src_name)
                if source is None:
                    continue

                df = source.get_history(symbol, frequency, start_time, end_time)
                if df is not None and not df.empty:
                    dfs.append(df)
                    used_sources.append(src_name)
                    logger.debug(f"历史数据: {symbol} ← {src_name} ({len(df)} rows)")
            except Exception as e:
                logger.debug(f"数据源 {src_name} 获取失败: {e}")

        if not dfs:
            return pd.DataFrame()

        if len(dfs) == 1:
            logger.info(f"历史数据: {symbol} ← {used_sources[0]} ({len(dfs[0])} rows)")
            return dfs[0]

        # 多源合并去重（按日期去重，保留第一个来源的数据）
        combined = pd.concat(dfs)
        if isinstance(combined.index, pd.DatetimeIndex):
            combined = combined[~combined.index.duplicated(keep='first')].sort_index()
        logger.info(f"历史数据: {symbol} ← {used_sources} ({len(combined)} rows, merged)")
        return combined

    # ==================== 原生数据源路径 ====================

    def _get_tick_via_sina(self, symbols: List[str], market_type: str) -> Dict[str, Dict]:
        """通过新浪接口获取行情"""
        from src.core.data.sina_utils import get_last_future_quotation, get_last_stock_quotation

        if market_type == "futures":
            codes = [BaseDataSource.strip_internal_prefix(s) for s in symbols]
            quotes = get_last_future_quotation(codes)
        else:
            quotes = get_last_stock_quotation(symbols)

        return {q.sec_code: q.to_dict() for q in quotes}

    def _get_tick_via_sohu(self, symbols: List[str]) -> Dict[str, Dict]:
        """通过搜狐接口获取指数行情（使用1分钟缓存，按需过滤）"""
        from src.core.data.sohu_utils import get_all_index_quotation

        quotes = get_all_index_quotation()
        idx_map: Dict[str, Dict] = {q.sec_code: q.to_dict() for q in quotes}
        result: Dict[str, Dict] = {}
        for sym in symbols:
            # 输入可能是 zs_000001.IDX 或 000001.IDX（被 strip_internal_prefix 处理后）
            code = sym.split(".", 1)[0] if "." in sym else sym
            if code in idx_map:
                result[sym] = idx_map[code]
        return result

    def _get_tick_via_tencent(self, symbols: List[str]) -> Dict[str, Dict]:
        """通过腾讯接口获取股票行情"""
        from src.core.data.tencent_utils import get_last_stock_quotation

        codes = [BaseDataSource.strip_internal_prefix(s) for s in symbols]
        quotes = get_last_stock_quotation(codes)
        return {q.sec_code: q.to_dict() for q in quotes}

    def _get_tick_via_adapter(self, source_name: str, symbols: List[str]) -> Dict[str, Dict]:
        """通过适配器获取行情"""
        source = self._get_source(source_name)
        if source is None:
            raise RuntimeError(f"数据源不可用: {source_name}")

        pure_symbols = [BaseDataSource.strip_internal_prefix(s) for s in symbols]
        return source.get_full_tick(pure_symbols)

    # ==================== 查询接口 ====================

    def get_routing_status(self) -> Dict:
        """
        获取当前路由状态

        Returns:
            {
                "sources": {name: {status, latency, degraded_since}},
                "active_routes": {market_type: {realtime: name, history: name}}
            }
        """
        with self._status_lock:
            sources = {}
            for name in set(list(REALTIME_PRIORITY.keys())):
                rt_list = self._get_priority_list(name, is_realtime=True)
                hist_list = self._get_priority_list(name, is_realtime=False)
                for src in set(rt_list + hist_list):
                    if src not in sources:
                        sources[src] = {
                            "status": self._source_status.get(src, SourceStatus.UNKNOWN),
                            "latency_ms": self._source_latency.get(src, -1),
                            "degraded_since": self._degraded_at.get(src),
                        }

        # 当前活跃路由
        active_routes = {}
        for mkt in REALTIME_PRIORITY:
            rt = self._select_source(mkt, is_realtime=True)
            hist = self._select_source(mkt, is_realtime=False)
            active_routes[mkt] = {"realtime": rt, "history": hist}

        return {
            "sources": sources,
            "active_routes": active_routes,
            "timestamp": datetime.now().isoformat(),
        }

    def get_source_candidates(self, symbol: str, is_realtime: bool = True) -> List[str]:
        """
        获取指定品种的所有候选数据源（按优先级排序，含状态）

        Args:
            symbol: 品种代码
            is_realtime: True=实时行情, False=历史数据

        Returns:
            候选数据源名称列表
        """
        mkt, _ = self._classify_symbol(symbol)
        priorities = REALTIME_PRIORITY if is_realtime else HISTORY_PRIORITY
        return priorities.get(mkt, ["builtin"])

    def disable_source(self, name: str):
        """禁用指定数据源"""
        with self._status_lock:
            self._source_status[name] = SourceStatus.DISABLED
        logger.info(f"数据源已禁用: {name}")

    def enable_source(self, name: str):
        """启用指定数据源"""
        with self._status_lock:
            self._source_status[name] = SourceStatus.UNKNOWN
        logger.info(f"数据源已启用: {name}")

    def force_source(self, name: str, symbols: List[str]) -> Dict[str, Dict]:
        """
        强制使用指定数据源获取行情（绕过自动选择）

        Args:
            name: 数据源名称
            symbols: 品种代码列表

        Returns:
            {symbol: {last_price, ...}}
        """
        mkt, _ = self._classify_symbol(symbols[0]) if symbols else ("stock", "")

        if name == "sina":
            return self._get_tick_via_sina(symbols, mkt)
        elif name == "sohu":
            return self._get_tick_via_sohu(symbols)
        elif name == "tencent":
            return self._get_tick_via_tencent(symbols)
        else:
            return self._get_tick_via_adapter(name, symbols)


# ==================== 全局单例 ====================

market_data_gateway = MarketDataGateway()
