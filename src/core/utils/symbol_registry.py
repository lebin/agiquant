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
from datetime import datetime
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

        # 按交易所分类（期货用）
        self._by_exchange: Dict[str, List[str]] = {}

        # 交易所→品种代码大小写约定（从文件系统自动检测，懒加载）
        # True = 该交易所品种代码使用大写，False = 小写
        self._futures_exchange_case_upper: Optional[Dict[str, bool]] = None

        self._loaded = False

        # 懒加载：首次调用时加载
        logger.debug("品种注册表初始化完成（懒加载模式）")

    def _detect_exchange_case_convention(self) -> Dict[str, bool]:
        """
        自动检测各期货交易所的品种代码大小写约定。

        通过检查本地数据目录中第一个子目录/文件的命名方式来判断：
        - cffex -> IC → uppercase
        - czce  -> AP → uppercase
        - dce   -> a  → lowercase
        - shfe  -> ad → lowercase

        Returns:
            {交易所大写代码: True=使用大写, False=使用小写}
        """
        if self._futures_exchange_case_upper is not None:
            return self._futures_exchange_case_upper

        result = {}
        code_d_dir = self.data_root / "code" / "d"

        if not code_d_dir.exists():
            logger.debug("数据目录不存在，无法自动检测交易所大小写约定，使用默认规则")
            # 回退默认规则（从 future_config.csv 交易所推断，CZCE/CFFEX 大写）
            result = {'CZCE': True, 'CFFEX': True}
            self._futures_exchange_case_upper = result
            return result

        # 交易所目录名→标准大写代码的映射
        _EX_DIR_MAP = {
            'shfe': 'SHFE', 'dce': 'DCE', 'czce': 'CZCE',
            'cffex': 'CFFEX', 'ine': 'INE', 'gfex': 'GFEX',
        }

        for dir_name, ex_code in _EX_DIR_MAP.items():
            ex_path = code_d_dir / dir_name
            if not ex_path.exists() or not ex_path.is_dir():
                continue
            try:
                # 检查第一个子目录的名称，判断是否包含大写字母
                sub_items = sorted([p.name for p in ex_path.iterdir() if p.is_dir()])
                if sub_items:
                    first = sub_items[0]
                    # 如果有任何ASCII大写字母，说明该交易所使用大写
                    is_upper = any(c.isupper() for c in first)
                    result[ex_code] = is_upper
                else:
                    # 没有子目录，无法判断，跳过
                    pass
            except (OSError, PermissionError):
                pass

        if not result:
            # 完全没有检测到任何交易所，使用默认规则
            result = {'CZCE': True, 'CFFEX': True}

        self._futures_exchange_case_upper = result
        logger.debug(f"交易所大小写约定（自动检测）: {result}")
        return result

    def _normalize_futures_code(self, code: str, exchange: str) -> str:
        """
        根据交易所约定标准化品种代码的大小写。

        Args:
            code: 原始品种代码（如 JM, rm, IF）
            exchange: 交易所代码（如 DCE, CZCE, CFFEX）

        Returns:
            标准化大小写的品种代码（如 jm, RM, IF）
        """
        case_map = self._detect_exchange_case_convention()
        is_upper = case_map.get(exchange, False)
        if is_upper:
            return code.upper()
        else:
            return code.lower()

    def is_exchange_uppercase(self, exchange: str) -> bool:
        """判断某交易所的品种代码是否使用大写"""
        case_map = self._detect_exchange_case_convention()
        return case_map.get(exchange.upper(), False)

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

                    # 按交易所分类
                    ex_key = exchange.upper()
                    if ex_key not in self._by_exchange:
                        self._by_exchange[ex_key] = []
                    self._by_exchange[ex_key].append(code)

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

                    # 按交易所分类（真实交易所 + 虚拟 FUND 交易所用于汇总所有基金）
                    ex_key = exchange.upper()
                    if ex_key not in self._by_exchange:
                        self._by_exchange[ex_key] = []
                    self._by_exchange[ex_key].append(code)
                    # FUND 虚拟交易所：汇总所有基金
                    if 'FUND' not in self._by_exchange:
                        self._by_exchange['FUND'] = []
                    self._by_exchange['FUND'].append(code)

            logger.debug(f"加载基金: {len(self._by_market['fund'])} 条")

        except Exception as e:
            logger.error(f"加载基金映射失败: {e}")

    def _load_futures(self):
        """加载期货品种（品种代码大小写依据交易所约定自动标准化）"""
        file_path = self.base_dir / "future_config.csv"
        if not file_path.exists():
            logger.warning(f"期货配置文件不存在: {file_path}")
            return

        # 提前触发大小写约定检测（基于文件系统）
        case_map = self._detect_exchange_case_convention()

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('品种代码', '').strip()
                    name = row.get('品种名称', '').strip()
                    exchange_raw = row.get('交易所代码', '').strip()
                    status = row.get('交易状态', 'E').strip()

                    if not code:
                        continue

                    exchange = exchange_raw.upper()

                    # 根据交易所约定标准化品种代码大小写
                    # （不从 CSV 中 Code 的大小写，而依据文件系统实际情况）
                    code = self._normalize_futures_code(code, exchange)

                    full_symbol = f"{code}.{exchange}"

                    info = SymbolInfo(
                        code=code,
                        name=name or code.upper(),
                        market='futures',
                        exchange=exchange,
                        status=status,
                        full_symbol=full_symbol,
                    )
                    self._symbols[code] = info
                    self._full_symbols[full_symbol] = info
                    self._by_market['futures'].append(code)

                    # 按交易所分类
                    if exchange not in self._by_exchange:
                        self._by_exchange[exchange] = []
                    self._by_exchange[exchange].append(code)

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
            with open(file_path, 'r', encoding='utf-8-sig') as f:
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
                    # 也注册 .IDX 后缀形式，与 normalize_kline_symbol 输出一致
                    self._full_symbols[f"{full_symbol}.IDX"] = info
                    self._by_market['index'].append(code)

                    # 按交易所分类
                    if 'INDEX' not in self._by_exchange:
                        self._by_exchange['INDEX'] = []
                    self._by_exchange['INDEX'].append(code)

            logger.debug(f"加载指数: {len(self._by_market['index'])} 条")

        except Exception as e:
            logger.error(f"加载指数映射失败: {e}")

    # ==================== 查询接口 ====================

    def _get_symbol_ci(self, code: str) -> Optional[SymbolInfo]:
        """
        大小写不敏感地获取品种信息。

        因为不同交易所的品种代码大小写约定不同（如 DCE 的 jm、CZCE 的 RM），
        查找时需要忽略大小写差异。
        """
        result = self._symbols.get(code)
        if result:
            return result
        # 回退：大小写不敏感查找
        code_lower = code.lower()
        for key, info in self._symbols.items():
            if key.lower() == code_lower:
                return info
        return None

    def get_symbol(self, code: str) -> Optional[SymbolInfo]:
        """根据代码获取品种信息（大小写不敏感）"""
        self._ensure_loaded()
        return self._get_symbol_ci(code)

    def get_symbol_by_full(self, full_symbol: str) -> Optional[SymbolInfo]:
        """根据完整代码获取品种信息"""
        self._ensure_loaded()
        return self._full_symbols.get(full_symbol)

    def resolve_symbol(self, symbol: str) -> Optional[dict]:
        """
        解析 symbol，支持多种格式缩写，返回标准化信息。

        输入格式支持：
        - jm2609.DCE → 直接返回
        - jm2609 → 查找品种jm，拼接交易所 → jm2609.DCE
        - jm09 → 展开为 jm2609（当前年份），拼接交易所 → jm2609.DCE
        - jm09.DCE → 同上
        - jm → 返回品种信息（无合约）

        Returns:
            {
                'prod_code': 'jm',           # 品种代码
                'contract_code': 'jm2609',   # 合约代码（可能为None）
                'full_symbol': 'jm2609.DCE', # 完整代码
                'exchange': 'DCE',
                'name': '焦煤',
                'market': 'futures',
                'original': 'jm09',          # 原始输入
                'was_expanded': True,        # 是否做了缩写展开
            }
            如果无法解析，返回 None。
        """
        self._ensure_loaded()

        symbol = symbol.strip()
        if not symbol:
            return None

        result = {
            'prod_code': None,
            'contract_code': None,
            'full_symbol': None,
            'exchange': None,
            'name': None,
            'market': None,
            'original': symbol,
            'was_expanded': False,
        }

        # 1. 尝试直接匹配 full_symbol（如 jm2609.DCE, jm.DCE）
        info = self._full_symbols.get(symbol)
        if info:
            result['prod_code'] = info.code
            result['full_symbol'] = info.full_symbol
            result['exchange'] = info.exchange
            result['name'] = info.name
            result['market'] = info.market
            return result

        # 2. 尝试直接匹配 code（如 jm, 000001），大小写不敏感
        info = self._get_symbol_ci(symbol)
        if info:
            result['prod_code'] = info.code
            result['full_symbol'] = info.full_symbol
            result['exchange'] = info.exchange
            result['name'] = info.name
            result['market'] = info.market
            return result

        # 3. 解析 "品种代码+数字" 格式（期货合约代码）
        #    如 jm2609, jm09, rb2501, cf509
        #    特殊：jm00 → 价格加权指数，不展开年份
        #    品种代码大小写依据 registry 中存储的正确大小写（由交易所约定决定）
        match = re.match(r'^([a-zA-Z]+)(\d+)$', symbol)
        if match:
            prod_code_lookup = match.group(1)
            digits = match.group(2)
            info = self._get_symbol_ci(prod_code_lookup)
            if info and info.market == 'futures':
                # 使用 registry 中正确大小写的品种代码
                prod_code = info.code
                contract_code = None
                if digits == "00":
                    # 加权指数代码，保持原样不展开（使用正确大小写）
                    contract_code = f"{prod_code}00"
                    result['was_expanded'] = False
                elif len(digits) == 2:
                    year_suffix = str(datetime.now().year)[2:]  # "26"
                    contract_code = f"{prod_code}{year_suffix}{digits}"
                    result['was_expanded'] = True
                elif len(digits) == 4:
                    contract_code = f"{prod_code}{digits}"
                else:
                    # 非标准长度，保持原样（但品种代码用正确大小写）
                    contract_code = f"{prod_code}{digits}"

                result['prod_code'] = prod_code
                result['contract_code'] = contract_code
                result['full_symbol'] = f"{contract_code}.{info.exchange}"
                result['exchange'] = info.exchange
                result['name'] = info.name
                result['market'] = info.market
                return result

        # 4. 解析 "品种代码+数字.交易所" 格式（如 jm09.DCE）
        #    特殊：jm00.DCE → 价格加权指数，不展开年份
        match = re.match(r'^([a-zA-Z]+)(\d+)\.(.+)$', symbol)
        if match:
            prod_code_lookup = match.group(1)
            digits = match.group(2)
            exchange = match.group(3).upper()
            info = self._get_symbol_ci(prod_code_lookup)
            if info and info.market == 'futures':
                # 使用 registry 中正确大小写的品种代码
                prod_code = info.code
                contract_code = None
                if digits == "00":
                    # 加权指数代码，保持原样不展开（使用正确大小写）
                    contract_code = f"{prod_code}00"
                    result['was_expanded'] = False
                elif len(digits) == 2:
                    year_suffix = str(datetime.now().year)[2:]
                    contract_code = f"{prod_code}{year_suffix}{digits}"
                    result['was_expanded'] = True
                elif len(digits) == 4:
                    contract_code = f"{prod_code}{digits}"
                else:
                    contract_code = f"{prod_code}{digits}"
                # 如果 input exchange 和注册的不一致，优先用注册的
                final_exchange = info.exchange

                result['prod_code'] = prod_code
                result['contract_code'] = contract_code
                result['full_symbol'] = f"{contract_code}.{final_exchange}"
                result['exchange'] = final_exchange
                result['name'] = info.name
                result['market'] = info.market
                return result

        # 5. 尝试非期货的 case-insensitive full_symbol 匹配
        #    （如 JM2609.DCE → 虽不匹配小写 full_symbol，但已在 path 4 处理）
        #    此处处理非期货情况
        info = self._full_symbols.get(symbol.lower()) if symbol.isascii() else None
        if info:
            result['prod_code'] = info.code
            result['full_symbol'] = info.full_symbol
            result['exchange'] = info.exchange
            result['name'] = info.name
            result['market'] = info.market
            return result

        return None

    def search(self, keyword: str = "", market: Optional[str] = None,
               exchange: Optional[str] = None,
               page: int = 1, page_size: int = 20) -> Tuple[List[SymbolInfo], int]:
        """
        搜索品种

        Args:
            keyword: 搜索关键词（匹配代码或名称）
                     支持期货合约代码搜索（如 rb2501 会匹配品种 rb）
            market: 市场过滤 (stock/fund/futures/index)
            exchange: 交易所过滤（如 DCE, SHFE, CZCE, INDEX 等）
            page: 页码（从1开始）
            page_size: 每页数量

        Returns:
            (结果列表, 总数)
        """
        self._ensure_loaded()

        # 确定搜索范围
        if exchange:
            exchange_str = str(exchange).upper()
            if exchange_str in self._by_exchange:
                codes = self._by_exchange[exchange_str][:]
            else:
                codes = []
        elif market and market in self._by_market:
            codes = self._by_market[market][:]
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
        self._by_exchange.clear()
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