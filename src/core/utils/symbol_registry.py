#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/symbol_registry.py

"""
品种注册表 - 统一管理所有可交易品种

功能：
1. 从 CSV 文件加载品种数据
2. 支持按代码、名称搜索
3. 支持分页
4. 支持按市场类型过滤

设计原则：
- 启动时加载到内存缓存
- 支持热刷新
- 不依赖第三方数据源 SDK
"""

import csv
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from src.config.settings import settings
from src.core.utils.logger import logger


@dataclass
class SymbolInfo:
    """品种信息"""
    code: str
    name: str
    market: str          # stock, fund, futures, index
    exchange: str        # SSE, SZSE, SHFE, DCE, etc.
    status: str = "E"    # E=正常, D=退市
    full_symbol: str = ""  # 完整代码（含交易所后缀）

    def to_dict(self) -> dict:
        return {
            'code': self.code,
            'name': self.name,
            'market': self.market,
            'exchange': self.exchange,
            'status': self.status,
            'full_symbol': self.full_symbol,
        }


class SymbolRegistry:
    """品种注册表（单例）"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if SymbolRegistry._initialized:
            return
        SymbolRegistry._initialized = True

        self.data_root = Path(settings.DATA_ROOT).expanduser()
        self.base_dir = self.data_root / "base"

        # 品种缓存
        self._symbols: Dict[str, SymbolInfo] = {}  # code -> SymbolInfo
        self._full_symbols: Dict[str, SymbolInfo] = {}  # full_symbol -> SymbolInfo

        # 按市场分类
        self._by_market: Dict[str, List[str]] = {
            'stock': [],
            'fund': [],
            'futures': [],
            'index': [],
        }

        self._loaded = False

        # 懒加载：首次调用时加载
        logger.debug("品种注册表初始化完成（懒加载模式）")

    def _ensure_loaded(self):
        """确保数据已加载"""
        if self._loaded:
            return

        logger.info("开始加载品种注册表...")

        # 加载股票
        self._load_stocks()

        # 加载基金
        self._load_funds()

        # 加载期货
        self._load_futures()

        # 加载指数
        self._load_indexes()

        self._loaded = True

        # 统计
        total = len(self._symbols)
        logger.info(f"品种注册表加载完成: 共 {total} 个品种 "
                    f"(股票: {len(self._by_market['stock'])}, "
                    f"基金: {len(self._by_market['fund'])}, "
                    f"期货: {len(self._by_market['futures'])}, "
                    f"指数: {len(self._by_market['index'])})")

    def _load_stocks(self):
        """加载股票"""
        file_path = self.base_dir / "stock_codes.csv"
        if not file_path.exists():
            logger.warning(f"股票映射文件不存在: {file_path}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('证券代码', '').strip()
                    name = row.get('证券名称', '').strip()
                    exchange = row.get('交易所代码', '').strip()
                    status = row.get('交易状态', 'E').strip()

                    if not code:
                        continue

                    # 转换交易所代码
                    exchange_map = {
                        'sse': 'SSE',
                        'szse': 'SZSE',
                        'bse': 'BSE',
                    }
                    exchange = exchange_map.get(exchange.lower(), exchange.upper())

                    full_symbol = f"{code}.{exchange}"

                    info = SymbolInfo(
                        code=code,
                        name=name or code,
                        market='stock',
                        exchange=exchange,
                        status=status,
                        full_symbol=full_symbol,
                    )
                    self._symbols[code] = info
                    self._full_symbols[full_symbol] = info
                    self._by_market['stock'].append(code)

            logger.debug(f"加载股票: {len(self._by_market['stock'])} 条")

        except Exception as e:
            logger.error(f"加载股票映射失败: {e}")

    def _load_funds(self):
        """加载基金"""
        file_path = self.base_dir / "fund_codes.csv"
        if not file_path.exists():
            logger.warning(f"基金映射文件不存在: {file_path}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('证券代码', '').strip()
                    name = row.get('证券名称', '').strip()
                    exchange = row.get('交易所代码', '').strip()
                    status = row.get('交易状态', 'E').strip()

                    if not code:
                        continue

                    exchange_map = {
                        'sse': 'SSE',
                        'szse': 'SZSE',
                    }
                    exchange = exchange_map.get(exchange.lower(), exchange.upper())

                    full_symbol = f"{code}.{exchange}"

                    info = SymbolInfo(
                        code=code,
                        name=name or code,
                        market='fund',
                        exchange=exchange,
                        status=status,
                        full_symbol=full_symbol,
                    )
                    self._symbols[code] = info
                    self._full_symbols[full_symbol] = info
                    self._by_market['fund'].append(code)

            logger.debug(f"加载基金: {len(self._by_market['fund'])} 条")

        except Exception as e:
            logger.error(f"加载基金映射失败: {e}")

    def _load_futures(self):
        """加载期货品种"""
        file_path = self.base_dir / "future_config.csv"
        if not file_path.exists():
            logger.warning(f"期货配置文件不存在: {file_path}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('品种代码', '').strip()
                    name = row.get('品种名称', '').strip()
                    exchange = row.get('交易所代码', '').strip()
                    status = row.get('交易状态', 'E').strip()

                    if not code:
                        continue

                    # 期货代码统一小写
                    code = code.lower()

                    full_symbol = f"{code}.{exchange.upper()}"

                    info = SymbolInfo(
                        code=code,
                        name=name or code.upper(),
                        market='futures',
                        exchange=exchange.upper(),
                        status=status,
                        full_symbol=full_symbol,
                    )
                    self._symbols[code] = info
                    self._full_symbols[full_symbol] = info
                    self._by_market['futures'].append(code)

            logger.debug(f"加载期货: {len(self._by_market['futures'])} 条")

        except Exception as e:
            logger.error(f"加载期货配置失败: {e}")

    def _load_indexes(self):
        """加载指数"""
        file_path = self.base_dir / "zscodes.csv"
        if not file_path.exists():
            logger.warning(f"指数映射文件不存在: {file_path}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('股指代码', '').strip()
                    name = row.get('股指名称', '').strip()

                    if not code:
                        continue

                    full_symbol = code

                    info = SymbolInfo(
                        code=code,
                        name=name or code,
                        market='index',
                        exchange='INDEX',
                        status='E',
                        full_symbol=full_symbol,
                    )
                    self._symbols[code] = info
                    self._full_symbols[full_symbol] = info
                    self._by_market['index'].append(code)

            logger.debug(f"加载指数: {len(self._by_market['index'])} 条")

        except Exception as e:
            logger.error(f"加载指数映射失败: {e}")

    # ==================== 查询接口 ====================

    def get_symbol(self, code: str) -> Optional[SymbolInfo]:
        """根据代码获取品种信息"""
        self._ensure_loaded()
        return self._symbols.get(code)

    def get_symbol_by_full(self, full_symbol: str) -> Optional[SymbolInfo]:
        """根据完整代码获取品种信息"""
        self._ensure_loaded()
        return self._full_symbols.get(full_symbol)

    def search(self, keyword: str = "", market: Optional[str] = None,
               page: int = 1, page_size: int = 20) -> Tuple[List[SymbolInfo], int]:
        """
        搜索品种

        Args:
            keyword: 搜索关键词（匹配代码或名称）
                     支持期货合约代码搜索（如 rb2501 会匹配品种 rb）
            market: 市场过滤 (stock/fund/futures/index)
            page: 页码（从1开始）
            page_size: 每页数量

        Returns:
            (结果列表, 总数)
        """
        self._ensure_loaded()

        # 确定搜索范围
        if market and market in self._by_market:
            codes = self._by_market[market]
        else:
            codes = list(self._symbols.keys())

        # 关键词搜索
        if keyword:
            keyword_lower = keyword.lower()
            matched = []
            for code in codes:
                info = self._symbols[code]
                if (keyword_lower in info.code.lower() or
                    keyword_lower in info.name.lower() or
                    keyword_lower in info.full_symbol.lower()):
                    matched.append(code)
                    continue

                # 期货合约代码匹配：如搜索 "rb2501" 时匹配品种 "rb"
                # 期货品种代码为纯字母（如 rb, cf, ma），合约代码为品种+数字
                if info.market == 'futures' and info.code.isalpha():
                    if keyword_lower.startswith(info.code.lower()):
                        matched.append(code)

            codes = matched

        # 排序（按代码）
        codes.sort()

        total = len(codes)

        # 分页
        start = (page - 1) * page_size
        end = start + page_size
        page_codes = codes[start:end]

        result = [self._symbols[code] for code in page_codes if code in self._symbols]

        return result, total

    def list_by_market(self, market: str) -> List[SymbolInfo]:
        """列出指定市场的所有品种"""
        self._ensure_loaded()
        codes = self._by_market.get(market, [])
        return [self._symbols[code] for code in codes if code in self._symbols]

    def get_all_codes(self) -> List[str]:
        """获取所有品种代码"""
        self._ensure_loaded()
        return list(self._symbols.keys())

    def get_all_full_symbols(self) -> List[str]:
        """获取所有完整代码"""
        self._ensure_loaded()
        return list(self._full_symbols.keys())

    def refresh(self):
        """刷新数据（重新加载）"""
        logger.info("刷新品种注册表...")
        self._symbols.clear()
        self._full_symbols.clear()
        for key in self._by_market:
            self._by_market[key] = []
        self._loaded = False
        self._ensure_loaded()

    def stats(self) -> dict:
        """获取统计信息"""
        self._ensure_loaded()
        return {
            'total': len(self._symbols),
            'by_market': {
                market: len(codes)
                for market, codes in self._by_market.items()
            },
            'loaded': self._loaded,
        }


# 全局单例
symbol_registry = SymbolRegistry()