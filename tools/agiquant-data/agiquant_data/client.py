# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: tools/agiquant-data/agiquant_data/client.py

"""
AgiQuantData — 量化数据统一接口 (完全独立版)

封装 agiquant-cli.sh 的全部功能为可编程 Python API。
**不依赖 agiquant 的 src 模块**，可拷贝到其他工程直接使用。

依赖: pandas, akshare（行情/分时），tqsdk（期货分钟线，可选）

用法:
    from agiquant_data import AgiQuantData

    aq = AgiQuantData("/path/to/data")
    df = aq.kline("rb", limit=10)
    quotes = aq.quick("futures")
"""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union

import pandas as pd

from . import presets
from . import symbol_utils as su


class AgiQuantData:
    """量化数据统一接口 — 零依赖 agiquant src。

    Args:
        data_root: 数据目录路径，需包含:
            - code/d/、code/w/、code/m/  — CSV K 线数据
            - base/                         — future_config.csv, stock_codes.csv 等配置
            - main/                         — main_future_*.json 主力合约映射
            留空则自动检测（从当前目录查找，或设为工作目录/data）

    用法:
        aq = AgiQuantData("/home/user/agiquant_data")
        aq = AgiQuantData()  # 自动检测
    """

    def __init__(self, data_root: Optional[str] = None):
        self.data_root = self._resolve_data_root(data_root)
        self._ensure_path(self.data_root)
        self._setup_env()

    # ------------------------------------------------------------------
    # 初始化
    # ------------------------------------------------------------------

    def _resolve_data_root(self, data_root: Optional[str]) -> Path:
        """解析数据根目录。"""
        if data_root:
            root = Path(data_root).resolve()
            if (root / "code" / "d").exists():
                return root

        # 自动检测
        return self._auto_detect_data_root()

    def _auto_detect_data_root(self) -> Path:
        """自动检测 data_root：
        1. 环境变量 AGIQUANT_DATA_ROOT
        2. 从当前模块向上查找 data/ 目录
        3. 当前工作目录下的 data/
        """
        env_root = os.environ.get("AGIQUANT_DATA_ROOT")
        if env_root:
            p = Path(env_root).resolve()
            if (p / "code" / "d").exists():
                return p

        current = Path(__file__).resolve().parent
        for _ in range(10):
            candidate = current / "data"
            if (candidate / "code" / "d").exists():
                return candidate
            current = current.parent

        cwd_data = Path.cwd() / "data"
        if (cwd_data / "code" / "d").exists():
            return cwd_data

        raise FileNotFoundError(
            "无法自动检测数据目录。请显式指定 data_root 参数，"
            "确保其包含 code/d/ 子目录"
        )

    @staticmethod
    def _ensure_path(data_root: Path):
        """确保关键子目录/文件存在。"""
        code_d = data_root / "code" / "d"
        if not code_d.exists():
            raise FileNotFoundError(
                f"数据目录不完整: {data_root}\n"
                f"缺少 {code_d} 子目录"
            )

    @staticmethod
    def _setup_env():
        """设置环境变量。"""
        os.environ.setdefault("ENABLE_HEALTH_CHECK", "0")

    # ------------------------------------------------------------------
    # 内部辅助
    # ------------------------------------------------------------------

    def _resolve_symbol(self, symbol: str) -> str:
        """解析品种代码：预设 → 补全后缀 → 期货主力合约"""
        if "." in symbol:
            return symbol

        # 先查预设
        if symbol in presets.KLINE_PRESETS:
            return presets.KLINE_PRESETS[symbol]

        # 智能补全
        return su.normalize_kline_symbol(symbol, str(self.data_root))

    def _resolve_symbols(self, symbols: List[str]) -> List[str]:
        """批量解析品种代码。"""
        return [self._resolve_symbol(s) for s in symbols]

    @staticmethod
    def _apply_filters(
        df: pd.DataFrame,
        limit: Optional[int] = None,
        fields: Optional[str] = None,
        head: Optional[int] = None,
        tail: Optional[int] = None,
    ) -> pd.DataFrame:
        """应用字段/条数过滤。"""
        if df.empty:
            return df

        out = df.copy()

        if fields:
            wanted = [f.strip() for f in fields.split(",")]
            available = [f for f in wanted if f in out.columns]
            if available:
                out = out[available]

        if limit and limit > 0:
            out = out.tail(limit)
        if head and head > 0:
            out = out.head(head)
        if tail and tail > 0:
            out = out.tail(tail)

        return out

    # ==================================================================
    # K 线数据查询（核心功能）
    # ==================================================================

    def kline(
        self,
        symbol: Optional[str] = None,
        *,
        symbols: Optional[List[str]] = None,
        frequency: str = "1d",
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: Optional[int] = None,
        fields: Optional[str] = None,
        head: Optional[int] = None,
        tail: Optional[int] = None,
    ) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """K 线历史数据查询。

        日线及以上周期：读本地 CSV（快速、离线可用）。
        分钟/小时线：通过 akshare (股票) 或 tqsdk (期货) 获取。

        Args:
            symbol: 单品种代码或预设名称。
                    预设: maotai, pingan, byd, sz50, hs300 等
                    期货裸代码: rb, jm, IF 等 → 自动解析主力合约
            symbols: 批量品种代码列表
            frequency: 1d/1w/1M/3M/1Y (日线以上)
                       1m/5m/15m/30m/1h/4h/8h/12h (日内)
            start: 开始日期
            end: 结束日期
            limit: 最近 N 条，无 start/end/limit 时默认 20
            fields: 指定字段，逗号分隔
            head: 前 N 条
            tail: 后 N 条

        Returns:
            单品种: pd.DataFrame (DatetimeIndex)
            批量:   Dict[str, pd.DataFrame]
        """
        raw_symbols: List[str] = []
        if symbols:
            raw_symbols = self._resolve_symbols(list(symbols))
        elif symbol:
            raw_symbols = [self._resolve_symbol(symbol)]
        else:
            raise ValueError("请指定 symbol 或 symbols")

        if not start and not end and not limit:
            limit = 20

        start_dt = su.parse_date(start) if start else None
        end_dt = su.parse_date(end) if end else None

        # 日线及以上：纯 CSV
        if su.is_daily_or_above(frequency):
            return self._kline_from_csv(
                raw_symbols, frequency, start_dt, end_dt,
                limit, fields, head, tail
            )

        # 分钟/小时线
        return self._kline_intraday(
            raw_symbols, frequency, start_dt, end_dt,
            limit, fields, head, tail
        )

    def _kline_from_csv(
        self,
        symbols: List[str],
        frequency: str,
        start: Optional[str],
        end: Optional[str],
        limit: Optional[int],
        fields: Optional[str],
        head: Optional[int],
        tail: Optional[int],
    ) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """从 CSV 读取日线/周线/月线。"""
        data_root = str(self.data_root)

        # 日线直接读，周/月从日线重采样
        load_freq = "1d" if frequency != "1d" else frequency

        results: Dict[str, pd.DataFrame] = {}
        for sym in symbols:
            df = su.load_csv(data_root, sym, load_freq, start, end)
            if not df.empty:
                if frequency != "1d":
                    df = su.resample_daily_to_higher(df, frequency)
                df = su.normalize_close_time(df, frequency)
                df = self._apply_filters(df, limit, fields, head, tail)
            results[sym] = df

        if len(symbols) == 1:
            return results.get(symbols[0], pd.DataFrame())
        return results

    def _kline_intraday(
        self,
        symbols: List[str],
        frequency: str,
        start: Optional[str],
        end: Optional[str],
        limit: Optional[int],
        fields: Optional[str],
        head: Optional[int],
        tail: Optional[int],
    ) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """获取分钟/小时线 K 线。"""
        results: Dict[str, pd.DataFrame] = {}
        for sym in symbols:
            type_ = su.resolve_symbol_type(sym)
            try:
                if type_ == "futures":
                    df = self._get_futures_intraday(sym, frequency, start, end)
                else:
                    df = self._get_stock_intraday(sym, frequency, start, end)
            except Exception as e:
                print(f"[警告] 获取 {sym} 分钟线失败: {e}", flush=True)
                df = pd.DataFrame()

            if not df.empty:
                df = self._apply_filters(df, limit, fields, head, tail)
            results[sym] = df

        if len(symbols) == 1:
            return results.get(symbols[0], pd.DataFrame())
        return results

    def _get_futures_intraday(
        self, symbol: str, frequency: str,
        start: Optional[str], end: Optional[str]
    ) -> pd.DataFrame:
        """获取期货分钟线 — 优先 tqsdk，回退 akshare。"""
        # 尝试 tqsdk
        tq_user = os.environ.get("TQ_USERNAME") or os.environ.get("TQ_ACCOUNT")
        tq_pass = os.environ.get("TQ_PASSWORD")
        if tq_user and tq_pass:
            try:
                return self._intraday_tqsdk(symbol, frequency, start, end)
            except Exception:
                pass

        # 回退 akshare
        return self._intraday_akshare(symbol, frequency, start, end)

    def _get_stock_intraday(
        self, symbol: str, frequency: str,
        start: Optional[str], end: Optional[str]
    ) -> pd.DataFrame:
        """获取股票/ETF/指数分钟线 — akshare。"""
        return self._intraday_akshare(symbol, frequency, start, end)

    def _intraday_tqsdk(
        self, symbol: str, frequency: str,
        start: Optional[str], end: Optional[str]
    ) -> pd.DataFrame:
        """通过 tqsdk 获取期货分钟线。"""
        try:
            from tqsdk import TqApi
        except ImportError:
            raise ImportError("tqsdk 未安装: pip install tqsdk")

        info = su.parse_symbol(symbol)
        tq_symbol = f"{info['exchange']}.{info['code']}"

        api = TqApi()
        try:
            duration = 60 * _duration_seconds(frequency)
            klines = api.get_kline_serial(
                tq_symbol, duration, data_length=2000
            )
            df = pd.DataFrame(klines)
            if not df.empty:
                df.rename(columns={
                    "open": "open", "high": "high", "low": "low",
                    "close": "close", "volume": "volume",
                }, inplace=True)
                for col in su.OHLCV_COLUMNS:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors="coerce")
                if "datetime" in df.columns:
                    df["datetime"] = pd.to_datetime(df["datetime"])
                    df.set_index("datetime", inplace=True)
            return df
        finally:
            api.close()

    def _intraday_akshare(
        self, symbol: str, frequency: str,
        start: Optional[str], end: Optional[str]
    ) -> pd.DataFrame:
        """通过 akshare 获取分钟线。"""
        try:
            import akshare as ak
        except ImportError:
            raise ImportError("akshare 未安装: pip install akshare")

        info = su.parse_symbol(symbol)
        type_ = su.resolve_symbol_type(symbol)

        period = _akshare_period(frequency)
        if type_ == "futures":
            # akshare 期货分钟线
            ak_symbol = f"{info['code']}"
            df = ak.futures_zh_minute_sina(symbol=ak_symbol, period=period)
        else:
            # akshare 股票分钟线: 需要 sh/sz 前缀格式
            exch = info["exchange"]
            ak_symbol = {
                "SSE": f"sh{info['code']}",
                "SH": f"sh{info['code']}",
                "SZSE": f"sz{info['code']}",
                "SZ": f"sz{info['code']}",
                "BSE": f"bj{info['code']}",
                "BJ": f"bj{info['code']}",
            }.get(exch, info["code"])
            df = ak.stock_zh_a_hist_min_em(
                symbol=ak_symbol, period=period, adjust=""
            )

        if df is None or df.empty:
            return pd.DataFrame()

        # 标准化列名
        col_map = {
            "时间": "datetime", "开盘": "open", "最高": "high",
            "最低": "low", "收盘": "close", "成交量": "volume",
            "成交额": "amount",
        }
        df.rename(columns=col_map, inplace=True)

        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
            df.set_index("datetime", inplace=True)

        for col in su.OHLCV_COLUMNS:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        return df

    def get_recent_kline(
        self, symbol: str, n: int = 10, frequency: str = "1d"
    ) -> pd.DataFrame:
        """快捷查询最近 N 条 K 线。"""
        return self.kline(symbol, frequency=frequency, limit=n)

    # ==================================================================
    # 分时图查询
    # ==================================================================

    def intraday(
        self, symbol: str, period: str = "1", limit: Optional[int] = None
    ) -> pd.DataFrame:
        """日内分时图数据查询（akshare stock_zh_a_minute）。

        Args:
            symbol: 品种代码
            period: 分时周期: 1/5/15/30/60
            limit: 最近 N 条

        Returns:
            pd.DataFrame
        """
        try:
            import akshare as ak
        except ImportError:
            raise ImportError("akshare 未安装: pip install akshare")

        resolved = self._resolve_symbol(symbol)
        info = su.parse_symbol(resolved)
        exch = info["exchange"]
        ak_symbol = {
            "SSE": f"sh{info['code']}",
            "SH": f"sh{info['code']}",
            "SZSE": f"sz{info['code']}",
            "SZ": f"sz{info['code']}",
        }.get(exch, resolved)

        period_map = {"1": "1", "5": "5", "15": "15", "30": "30", "60": "60"}
        p = period_map.get(str(period), "1")

        df = ak.stock_zh_a_minute(symbol=ak_symbol, period=p)
        if df is None or df.empty:
            return pd.DataFrame()

        # 标准化
        df.rename(columns={
            "时间": "datetime", "开盘": "open", "最高": "high",
            "最低": "low", "收盘": "close", "成交量": "volume",
        }, inplace=True)
        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
            df.set_index("datetime", inplace=True)

        if limit and limit > 0:
            df = df.tail(limit)

        return df

    # ==================================================================
    # 实时行情
    # ==================================================================

    def quote(self, symbols: str) -> List[Dict]:
        """实时行情查询。

        Args:
            symbols: 逗号分隔的品种代码，或预设组合名
                     (metals/blacks/oils/index_futures/etfs)

        Returns:
            List[Dict]: 行情数据列表
        """
        if symbols in presets.QUOTE_PRESETS:
            symbols_str = presets.QUOTE_PRESETS[symbols]
        else:
            symbols_str = symbols

        raw_symbols = [s.strip() for s in symbols_str.split(",") if s.strip()]
        if not raw_symbols:
            raise ValueError("未提供有效品种代码")

        return self._get_realtime_quotes(raw_symbols)

    def quick(self, group: str) -> List[Dict]:
        """一键查看主流品种行情。

        Args:
            group: futures(期货), stocks(股票), etfs(ETF)

        Returns:
            List[Dict]
        """
        if group not in presets.QUICK_PRESETS:
            raise ValueError(
                f"未知分组 '{group}'，可选: {list(presets.QUICK_PRESETS.keys())}"
            )
        return self.quote(presets.QUICK_PRESETS[group])

    def _get_realtime_quotes(self, symbols: List[str]) -> List[Dict]:
        """获取实时行情 — 优先 tqsdk (期货)，回退 akshare。"""
        try:
            return self._quotes_akshare(symbols)
        except Exception as e:
            raise RuntimeError(f"行情查询失败: {e}") from e

    def _quotes_akshare(self, symbols: List[str]) -> List[Dict]:
        """通过 akshare 获取实时行情。"""
        import akshare as ak

        results = []
        for sym in symbols:
            try:
                info = su.parse_symbol(sym)
                type_ = su.resolve_symbol_type(sym)

                if type_ == "futures":
                    df = ak.futures_zh_spot(symbol=info["code"], market="CF")
                    if df is not None and not df.empty:
                        row = df.iloc[0].to_dict()
                        results.append({
                            "sec_code": sym,
                            "name": row.get("symbol", info["code"]),
                            "last_price": float(row.get("current_price", 0)),
                            "open": float(row.get("open", 0)),
                            "high": float(row.get("high", 0)),
                            "low": float(row.get("low", 0)),
                            "pre_close": float(row.get("pre_close", 0)),
                            "volume": float(row.get("volume", 0)),
                            "open_interest": float(row.get("open_interest", 0)),
                        })
                else:
                    exch = info["exchange"]
                    ak_sym = {
                        "SSE": f"sh{info['code']}",
                        "SH": f"sh{info['code']}",
                        "SZSE": f"sz{info['code']}",
                        "SZ": f"sz{info['code']}",
                    }.get(exch, sym)
                    df = ak.stock_zh_a_spot_em()
                    if df is not None and not df.empty:
                        matched = df[df["代码"] == info["code"]]
                        if not matched.empty:
                            row = matched.iloc[0].to_dict()
                            results.append({
                                "sec_code": sym,
                                "name": row.get("名称", info["code"]),
                                "last_price": float(row.get("最新价", 0)),
                                "open": float(row.get("今开", 0)),
                                "high": float(row.get("最高", 0)),
                                "low": float(row.get("最低", 0)),
                                "pre_close": float(row.get("昨收", 0)),
                                "volume": float(row.get("成交量", 0)),
                                "amount": float(row.get("成交额", 0)),
                            })
            except Exception:
                results.append({
                    "sec_code": sym,
                    "name": sym,
                    "error": "获取失败",
                })
            time.sleep(0.3)

        return results

    # ==================================================================
    # 策略回测 (需 agiquant src)
    # ==================================================================

    def list_strategies(self) -> Dict[str, Dict[str, str]]:
        """列出所有可用内置策略。

        注意：此功能依赖 agiquant 项目的 src/strategies/ 模块。
        如果 agiquant-data 是独立使用的（无 agiquant src），会抛出 NotImplementedError。
        """
        raise NotImplementedError(
            "策略回测功能依赖 agiquant 项目的 src/ 模块。\n"
            "如需在独立环境中使用策略回测，请安装完整 agiquant 项目，"
            "或使用 AgiQuantData.from_agiquant() 构造实例。"
        )

    def backtest(self, strategy: str, symbol: str, **kwargs) -> Dict:
        """单策略回测。

        注意：此功能依赖 agiquant 项目的 src/ 模块。
        """
        raise NotImplementedError(
            "策略回测功能依赖 agiquant 项目的 src/ 模块。\n"
            "如需在独立环境中使用，请安装完整 agiquant 项目。"
        )

    def compare_strategies(self, symbol: str, **kwargs) -> List[Dict]:
        """对比所有策略。

        注意：此功能依赖 agiquant 项目的 src/ 模块。
        """
        raise NotImplementedError(
            "策略回测功能依赖 agiquant 项目的 src/ 模块。\n"
            "如需在独立环境中使用，请安装完整 agiquant 项目。"
        )

    def resolve_strategy_name(self, strategy_id: str) -> Optional[Dict[str, str]]:
        """解析策略名称和版本。

        注意：此功能依赖 agiquant 项目的 src/ 模块。
        """
        raise NotImplementedError(
            "策略回测功能依赖 agiquant 项目的 src/ 模块。\n"
            "如需在独立环境中使用，请安装完整 agiquant 项目。"
        )

    # ==================================================================
    # 数据管理 (需 agiquant src)
    # ==================================================================

    def data_update(self, task: str = "all", **kwargs) -> None:
        """本地数据下载与更新。

        注意：此功能依赖 agiquant 项目的 DataUpdater 模块。
        在独立环境中无法使用。请使用 agiquant-cli.sh 的 data 命令。
        """
        raise NotImplementedError(
            "数据更新功能依赖 agiquant 项目的 DataUpdater 模块。\n"
            "如需更新数据，请使用:\n"
            "  cd /path/to/agiquant && sh/agiquant-cli.sh data {task}\n"
            "或在完整 agiquant 项目中安装 agiquant-data。"
        )

    # ==================================================================
    # 信息查询
    # ==================================================================

    def symbol_name(self, symbol: str) -> str:
        """查询品种中文名称。

        Args:
            symbol: 品种代码（可含预设名）

        Returns:
            中文名称，查不到返回空字符串
        """
        resolved = self._resolve_symbol(symbol)
        return su.resolve_symbol_name(resolved, str(self.data_root))

    def symbol_type(self, symbol: str) -> str:
        """查询品种类型。

        Returns:
            'futures' | 'stock' | 'fund' | 'index' | 'unknown'
        """
        resolved = self._resolve_symbol(symbol)
        return su.resolve_symbol_type(resolved)

    # ==================================================================
    # 静态工厂方法
    # ==================================================================

    @staticmethod
    def from_agiquant(project_root: Optional[str] = None):
        """从 agiquant 项目根目录创建实例（自动使用 data/ 子目录）。

        使用此方法可以同时访问 K 线数据和策略回测功能。

        Args:
            project_root: agiquant 项目根目录（含 src/ 和 data/）

        Returns:
            AgiQuantData 实例
        """
        if project_root:
            root = Path(project_root).resolve()
        else:
            # 自动检测
            current = Path(__file__).resolve().parent
            for _ in range(10):
                if (current / "src" / "cli" / "main.py").exists():
                    root = current
                    break
                current = current.parent
            else:
                raise FileNotFoundError("无法自动检测 agiquant 项目根目录")

        data_root = root / "data"
        if not data_root.exists():
            raise FileNotFoundError(f"数据目录不存在: {data_root}")

        instance = AgiQuantData(str(data_root))
        instance._project_root = root
        return instance


# ==================== 内部辅助 ====================

def _duration_seconds(frequency: str) -> int:
    """频率字符串 → 秒数。"""
    freq = frequency.lower()
    if freq.endswith("m"):
        return int(freq[:-1]) * 60
    if freq.endswith("h"):
        return int(freq[:-1]) * 3600
    return 60  # 默认 1 分钟


def _akshare_period(frequency: str) -> str:
    """频率 → akshare period 参数。"""
    freq = frequency.lower()
    if freq == "1m":
        return "1"
    if freq == "5m":
        return "5"
    if freq == "15m":
        return "15"
    if freq == "30m":
        return "30"
    if freq in ("1h", "60m"):
        return "60"
    return "5"
