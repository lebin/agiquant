#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: symbol_resolver.py
# 相对路径: src/core/utils/symbol_resolver.py
# 功能: 智能品种解析器，支持模糊搜索、自动补全、主力合约展开
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
智能品种解析器

功能：
1. 模糊搜索：支持代码、名称、拼音搜索
2. 自动补全：根据输入智能推荐匹配品种
3. 主力合约展开：期货品种代码自动展开为当前主力合约
4. 数据源自动选择：根据品种类型选择最佳数据源

设计原则：
- 无需输入完整代码或交易所后缀
- 期货品种代码自动匹配主力合约
- 股票/基金/指数自动补全
"""

import re
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from src.core.utils.logger import logger


class SymbolResolver:
    """智能品种解析器"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        self._symbol_registry = None
        self._futures_manager = None

    def _get_registry(self):
        """延迟加载品种注册表"""
        if self._symbol_registry is None:
            from src.core.utils.symbol_registry import symbol_registry
            self._symbol_registry = symbol_registry
        return self._symbol_registry

    def _get_futures_manager(self):
        """延迟加载期货配置管理器"""
        if self._futures_manager is None:
            from src.config.futures_config_manager import FuturesConfigManager
            self._futures_manager = FuturesConfigManager()
        return self._futures_manager

    def search(self, keyword: str, limit: int = 10) -> List[Dict]:
        """
        智能搜索品种

        支持：
        - 代码搜索：jm, rb2501, 000001
        - 名称搜索：焦煤, 螺纹钢, 平安银行
        - 模糊匹配：部分代码或名称

        Args:
            keyword: 搜索关键词
            limit: 返回数量限制

        Returns:
            匹配的品种列表
        """
        if not keyword or len(keyword.strip()) == 0:
            return []

        keyword = keyword.strip().lower()
        results = []

        # 1. 搜索期货品种
        futures_results = self._search_futures(keyword, limit)
        results.extend(futures_results)

        # 2. 搜索股票/基金/指数
        stock_results = self._search_stocks(keyword, limit - len(results))
        results.extend(stock_results)

        # 3. 按匹配度排序
        results = self._rank_results(results, keyword)

        return results[:limit]

    def _search_futures(self, keyword: str, limit: int) -> List[Dict]:
        """搜索期货品种（支持品种代码、名称、合约代码）"""
        results = []
        try:
            manager = self._get_futures_manager()
            all_codes = manager.list_all_codes()

            # 解析：关键词可能是"品种代码+数字"格式（如 jd01, jd2701）
            contract_match = re.match(r'^([a-zA-Z]+)(\d+)$', keyword)
            base_code_from_contract = contract_match.group(1) if contract_match else None

            for code in all_codes:
                config = manager.get_config(code)
                if not config:
                    continue

                name = config.get('name', '')
                code_lower = code.lower()

                # 匹配：品种代码/名称包含关键词，或合约代码的品种部分匹配
                matched = (keyword in code_lower or
                           keyword in name.lower() or
                           keyword.upper() in code)

                # 额外匹配：用户输入合约代码（如 jd01, jd2701），匹配品种部分
                if not matched and base_code_from_contract:
                    matched = (base_code_from_contract.lower() == code_lower or
                               base_code_from_contract.upper() == code)

                if matched:
                    exchange = config.get('exchange', '')
                    # 如果用户输入的是合约代码（非纯品种），直接用输入的合约
                    if contract_match and base_code_from_contract and base_code_from_contract.lower() == code_lower:
                        # 处理合约代码缩写：jd01 → jd2601, jd2701 → jd2701（保持原样）
                        from src.core.utils.symbol_registry import SymbolRegistry
                        reg = SymbolRegistry()
                        resolved = reg.resolve_symbol(keyword)
                        if resolved and resolved.get('contract_code'):
                            main_contract = resolved['contract_code']
                            full_symbol = resolved.get('full_symbol', f"{main_contract}.{exchange}")
                        else:
                            main_contract = keyword
                            full_symbol = f"{main_contract}.{exchange}" if exchange else main_contract
                    else:
                        # 纯品种代码或名称 → 返回主力合约
                        main_contract = self._get_main_contract(code, config)
                        full_symbol = f"{main_contract}.{exchange}" if main_contract and exchange else main_contract

                    results.append({
                        'symbol': main_contract,
                        'full_symbol': full_symbol,
                        'contract_code': main_contract,
                        'code': code,
                        'name': name,
                        'market': 'futures',
                        'exchange': exchange,
                        'type': '期货',
                        'display': f"{main_contract} {name}",
                    })

                    if len(results) >= limit:
                        break
        except Exception as e:
            logger.debug(f"搜索期货品种失败: {e}")

        return results

    def _search_stocks(self, keyword: str, limit: int) -> List[Dict]:
        """搜索股票/基金/指数"""
        results = []
        try:
            registry = self._get_registry()

            # 搜索所有品种
            items, _ = registry.search(keyword=keyword, page=1, page_size=limit)

            for item in items:
                market_type = item.market if hasattr(item, 'market') else 'stock'
                type_label = {'stock': '股票', 'fund': '基金', 'index': '指数'}.get(market_type, market_type)

                results.append({
                    'symbol': item.full_symbol or item.code,
                    'code': item.code,
                    'name': item.name,
                    'market': market_type,
                    'exchange': item.exchange,
                    'type': type_label,
                    'display': f"{item.code} {item.name} ({item.exchange})",
                })
        except Exception as e:
            logger.debug(f"搜索股票品种失败: {e}")

        return results

    def _get_main_contract(self, prod_code: str, config: Dict) -> str:
        """
        获取期货品种的主力合约代码

        优先从真实主力合约数据（基于持仓量/成交量）获取，
        回退为日期推算（品种代码 + 当前年月）
        """
        # 从 registry 获取正确大小写的品种代码
        try:
            from src.core.utils.symbol_registry import SymbolRegistry
            reg = SymbolRegistry()
            prod_code_normalized = reg._normalize_futures_code(
                prod_code, config.get('exchange', '').upper()
            )
        except Exception:
            prod_code_normalized = prod_code

        exchange = config.get('exchange', '').lower()

        # 优先从真实主力合约数据文件获取
        try:
            from src.core.data.local_data.main_future import get_last_main_future_contract
            main_contract = get_last_main_future_contract(exchange, prod_code_normalized)
            if main_contract:
                return main_contract
        except Exception:
            pass

        # 回退：使用当前年月拼接
        now = datetime.now()
        year = now.year % 100
        month = now.month
        main_contract = f"{prod_code_normalized}{year:02d}{month:02d}"
        return main_contract

    def _rank_results(self, results: List[Dict], keyword: str) -> List[Dict]:
        """按匹配度排序"""
        def score(item):
            code = item.get('code', '').lower()
            name = item.get('name', '').lower()

            # 精确匹配代码
            if code == keyword:
                return 100
            # 代码以关键词开头
            if code.startswith(keyword):
                return 80
            # 代码包含关键词
            if keyword in code:
                return 60
            # 名称包含关键词
            if keyword in name:
                return 40
            return 0

        return sorted(results, key=score, reverse=True)

    def resolve_symbol(self, input_text: str) -> Dict:
        """
        解析用户输入，返回标准化的品种信息

        Args:
            input_text: 用户输入（可以是代码、名称、或混合）

        Returns:
            {
                'symbol': 标准化代码,
                'name': 品种名称,
                'market': 市场类型,
                'exchange': 交易所,
                'data_source': 推荐数据源,
                'confidence': 匹配置信度,
            }
        """
        if not input_text:
            return None

        input_text = input_text.strip()

        # 1. 尝试直接匹配
        direct_match = self._direct_match(input_text)
        if direct_match:
            return direct_match

        # 2. 搜索匹配
        results = self.search(input_text, limit=1)
        if results:
            result = results[0]
            result['confidence'] = 'high'
            result['data_source'] = self._suggest_data_source(result)
            return result

        # 3. 无法匹配
        return {
            'symbol': input_text,
            'name': '',
            'market': 'unknown',
            'exchange': '',
            'data_source': 'builtin',
            'confidence': 'none',
        }

    def _direct_match(self, text: str) -> Optional[Dict]:
        """直接匹配（精确匹配代码或完整代码）"""
        try:
            registry = self._get_registry()

            # 尝试完整代码匹配
            info = registry.get_symbol_by_full(text)
            if info:
                return {
                    'symbol': info.full_symbol,
                    'code': info.code,
                    'name': info.name,
                    'market': info.market,
                    'exchange': info.exchange,
                    'data_source': self._suggest_data_source({'market': info.market, 'exchange': info.exchange}),
                    'confidence': 'exact',
                }

            # 尝试代码匹配
            info = registry.get_symbol(text)
            if info:
                return {
                    'symbol': info.full_symbol,
                    'code': info.code,
                    'name': info.name,
                    'market': info.market,
                    'exchange': info.exchange,
                    'data_source': self._suggest_data_source({'market': info.market, 'exchange': info.exchange}),
                    'confidence': 'exact',
                }
        except Exception:
            pass

        return None

    def _suggest_data_source(self, symbol_info: Dict) -> str:
        """根据品种信息推荐数据源"""
        market = symbol_info.get('market', '')
        exchange = symbol_info.get('exchange', '')

        # 期货品种 → 新浪
        if market == 'futures' or exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
            return 'sina'

        # 指数 → 搜狐
        if market == 'index':
            return 'sohu'

        # 股票/基金 → 腾讯
        if market in ['stock', 'fund'] or exchange in ['SSE', 'SZSE', 'BSE']:
            return 'tencent'

        return 'builtin'

    def get_main_contract(self, prod_code: str) -> str:
        """
        获取品种的主力合约代码

        Args:
            prod_code: 品种代码（如 jm, rb, RM, IF）

        Returns:
            主力合约代码（如 jm2501, rb2501, RM2501, IF2501）
            品种代码大小写依据 SymbolRegistry 中的正确约定
        """
        try:
            manager = self._get_futures_manager()
            config = manager.get_config(prod_code.upper())
            if config:
                return self._get_main_contract(prod_code, config)
        except Exception:
            pass

        # 默认返回当前年月（大小写依据 registry 约定）
        try:
            from src.core.utils.symbol_registry import SymbolRegistry
            reg = SymbolRegistry()
            # 尝试推断交易所
            exchange = None
            info = reg.resolve_symbol(prod_code)
            if info:
                exchange = info.get('exchange', '')
            prod_code_cased = reg._normalize_futures_code(prod_code, exchange or '')
        except Exception:
            prod_code_cased = prod_code
        now = datetime.now()
        return f"{prod_code_cased}{now.year % 100:02d}{now.month:02d}"

    def get_available_data_sources(self, symbol: str) -> List[Dict]:
        """获取品种可用的数据源列表"""
        sources = []

        # 检查各数据源可用性
        from src.core.data.data_source_factory import data_source_factory

        all_sources = ['builtin', 'sina', 'sohu', 'tencent', 'akshare', 'tqsdk', 'tickflow', 'tushare']

        for source_name in all_sources:
            try:
                # 尝试获取数据源实例
                source = data_source_factory._get_source(source_name, symbol)
                sources.append({
                    'name': source_name,
                    'available': True,
                    'status': '可用',
                })
            except Exception:
                sources.append({
                    'name': source_name,
                    'available': False,
                    'status': '不可用',
                })

        return sources


# 全局单例
symbol_resolver = SymbolResolver()
