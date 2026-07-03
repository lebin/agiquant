#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/utils/symbol_manager.py

"""
代码规范管理器 - 加载映射文件，提供查询接口

映射文件位置: {DATA_ROOT}/base/
    - stock_codes.csv   股票映射
    - fund_codes.csv    基金映射
    - zscodes.csv       指数映射

功能：
1. 解析品种代码，判断类型（股票/基金/期货/指数）
2. 获取品种名称
3. 转换为各数据源所需的代码格式
4. 列出所有品种

设计原则：
- 不依赖任何第三方数据源 SDK
- 从 CSV 文件加载映射数据
- 遵循《本地K线数据使用规范》
"""

import csv
import re
from pathlib import Path
from typing import Dict, Optional, List
from src.config.settings import settings
from src.core.utils.logger import logger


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


class SymbolManager:
    """代码规范管理器"""

    def __init__(self):
        """初始化代码管理器，加载映射文件"""
        self.data_root = Path(settings.DATA_ROOT).expanduser()
        self.base_dir = self.data_root / "base"

        # 映射数据
        self.stock_codes: Dict[str, Dict] = {}   # 代码 -> {name, type, exchange, status}
        self.fund_codes: Dict[str, Dict] = {}    # 代码 -> {name, type, exchange, status}
        self.index_codes: Dict[str, str] = {}    # 代码 -> 名称

        # 交易所映射
        self.exchange_mapping = {
            'SH': 'sse', 'SZ': 'szse', 'BJ': 'bse',
            'HK': 'hk', 'HGT': 'hgt', 'SGT': 'sgt',
            'SHFE': 'shfe', 'DCE': 'dce', 'CZCE': 'czce',
            'CFFEX': 'cffex', 'INE': 'ine', 'GFEX': 'gfex',
        }

        self.stock_exchanges = ['SH', 'SZ', 'BJ', 'HK', 'HGT', 'SGT',
                                 'SSE', 'SZSE', 'BSE']  # 长格式别名（对应 SH/SZ/BJ）
        self.futures_exchanges = ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']

        # 加载映射文件
        self._load_mappings()

    def _load_mappings(self):
        """加载所有映射文件"""
        self._load_stock_codes()
        self._load_fund_codes()
        self._load_index_codes()

    def _load_stock_codes(self):
        """加载股票映射"""
        file_path = self.base_dir / "stock_codes.csv"
        if not file_path.exists():
            logger.warning(f"股票映射文件不存在: {file_path}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('证券代码', '').strip()
                    if not code:
                        continue
                    self.stock_codes[code] = {
                        'name': row.get('证券名称', ''),
                        'type': row.get('证券类型', 's'),
                        'exchange': row.get('交易所代码', ''),
                        'status': row.get('交易状态', 'E'),
                    }
            logger.info(f"加载股票映射: {len(self.stock_codes)} 条")
        except Exception as e:
            logger.error(f"加载股票映射失败: {e}")

    def _load_fund_codes(self):
        """加载基金映射"""
        file_path = self.base_dir / "fund_codes.csv"
        if not file_path.exists():
            logger.warning(f"基金映射文件不存在: {file_path}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('证券代码', '').strip()
                    if not code:
                        continue
                    self.fund_codes[code] = {
                        'name': row.get('证券名称', ''),
                        'type': row.get('证券类型', 'd'),
                        'exchange': row.get('交易所代码', ''),
                        'status': row.get('交易状态', 'E'),
                    }
            logger.info(f"加载基金映射: {len(self.fund_codes)} 条")
        except Exception as e:
            logger.error(f"加载基金映射失败: {e}")

    def _load_index_codes(self):
        """加载指数映射"""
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
                    self.index_codes[code] = name
            logger.info(f"加载指数映射: {len(self.index_codes)} 条")
        except Exception as e:
            logger.error(f"加载指数映射失败: {e}")

    # ==================== 核心查询接口 ====================

    def parse_symbol(self, symbol: str) -> Dict:
        """
        解析代码，返回完整信息

        Args:
            symbol: 品种代码（如 'rb2401.SHFE', '000001.SZ'）

        Returns:
            包含 code, exchange, type, name, status 的字典
        """
        if '.' not in symbol:
            raise ValueError(f"代码格式错误: {symbol}")

        code, exchange = symbol.split('.')
        exchange = exchange.upper()

        symbol_type = self._get_symbol_type(code, exchange)
        info = {
            'code': code,
            'exchange': exchange,
            'full_symbol': symbol,
            'type': symbol_type,
            'name': '',
            'status': 'E',
        }

        # 从映射文件中补充信息
        if symbol_type == 'stock' and code in self.stock_codes:
            info['name'] = self.stock_codes[code].get('name', '')
            info['status'] = self.stock_codes[code].get('status', 'E')
        elif symbol_type == 'fund' and code in self.fund_codes:
            info['name'] = self.fund_codes[code].get('name', '')
            info['status'] = self.fund_codes[code].get('status', 'E')
        elif symbol_type == 'index' and code in self.index_codes:
            info['name'] = self.index_codes.get(code, '')

        return info

    def _get_symbol_type(self, code: str, exchange: str) -> str:
        """判断品种类型"""
        # 指数交易所
        if exchange in ('IDX', 'INDEX'):
            return 'index'

        if exchange in self.futures_exchanges:
            return 'futures'

        if exchange in self.stock_exchanges:
            if code in self.index_codes:
                return 'index'
            if code in self.fund_codes:
                return 'fund'
            if code in self.stock_codes:
                return 'stock'

            # 代码规则推断
            if code.startswith('zs_'):
                return 'index'
            if code.startswith('0') or code.startswith('3') or \
               code.startswith('6') or code.startswith('8') or code.startswith('9'):
                if code.startswith('5') or code.startswith('1'):
                    if len(code) == 6 and code in self.fund_codes:
                        return 'fund'
                return 'stock'

        return 'unknown'

    # ==================== 便捷查询 ====================

    def get_symbol_name(self, symbol: str) -> str:
        """获取品种名称"""
        info = self.parse_symbol(symbol)
        return info.get('name', '')

    def get_symbol_type(self, symbol: str) -> str:
        """获取品种类型"""
        info = self.parse_symbol(symbol)
        return info.get('type', 'unknown')

    def is_stock(self, symbol: str) -> bool:
        """判断是否为股票"""
        return self.get_symbol_type(symbol) == 'stock'

    def is_fund(self, symbol: str) -> bool:
        """判断是否为基金"""
        return self.get_symbol_type(symbol) == 'fund'

    def is_futures(self, symbol: str) -> bool:
        """判断是否为期货"""
        return self.get_symbol_type(symbol) == 'futures'

    def is_index(self, symbol: str) -> bool:
        """判断是否为指数"""
        return self.get_symbol_type(symbol) == 'index'

    def is_active(self, symbol: str) -> bool:
        """判断品种是否正常交易"""
        info = self.parse_symbol(symbol)
        return info.get('status', 'E') == 'E'

    # ==================== 代码格式转换 ====================

    def to_tqsdk(self, symbol: str) -> str:
        """
        转换为 TqSdk 格式

        支持多种输入格式:
        - jm2609.DCE → DCE.jm2609
        - RM2609.CZCE → czce.RM609  (CZCE用3位数字: 1位年+2位月)
        - jm2609 → 自动查找交易所后转换
        - jm → 品种代码，自动查找
        """
        # 如果已有交易所后缀，直接解析
        if '.' in symbol:
            info = self.parse_symbol(symbol)
            if info['type'] != 'futures':
                raise ValueError(f"TqSdk 只支持期货: {symbol}")
            tqsdk_exchange = self.exchange_mapping.get(info['exchange'], info['exchange'])
            code = info['code']
            # CZCE 合约代码是3位数字（1位年+2位月），4位转3位
            if info['exchange'].upper() == 'CZCE':
                code = _to_czce_3digit(code)
            return f"{tqsdk_exchange}.{code}"

        # 没有交易所后缀，从期货配置中查找
        import re
        prod_code = re.sub(r'\d+', '', symbol).upper()

        try:
            from src.config.futures_config_manager import FuturesConfigManager
            manager = FuturesConfigManager()
            config = manager.get_config(prod_code)
            if config:
                exchange = config.get('exchange', '').upper()
                tqsdk_exchange = self.exchange_mapping.get(exchange, exchange)
                code = symbol
                if exchange == 'CZCE':
                    code = _to_czce_3digit(code)
                return f"{tqsdk_exchange}.{code}"
        except Exception:
            pass

        raise ValueError(f"无法转换为TqSdk格式: {symbol}")

    def to_xtquant(self, symbol: str) -> str:
        """转换为 miniQMT 格式"""
        return symbol

    # ==================== 列表查询 ====================

    def list_stocks(self, active_only: bool = True) -> List[str]:
        """列出所有股票代码"""
        codes = list(self.stock_codes.keys())
        if active_only:
            codes = [c for c in codes if self.stock_codes[c].get('status', 'E') == 'E']
        return sorted(codes)

    def list_funds(self, active_only: bool = True) -> List[str]:
        """列出所有基金代码"""
        codes = list(self.fund_codes.keys())
        if active_only:
            codes = [c for c in codes if self.fund_codes[c].get('status', 'E') == 'E']
        return sorted(codes)

    def list_indexes(self) -> List[str]:
        """列出所有指数代码"""
        return sorted(self.index_codes.keys())

    def list_by_type(self, symbol_type: str) -> List[str]:
        """按类型列出代码"""
        type_map = {
            'stock': self.list_stocks,
            'fund': self.list_funds,
            'index': self.list_indexes,
        }
        if symbol_type in type_map:
            return type_map[symbol_type]()
        return []