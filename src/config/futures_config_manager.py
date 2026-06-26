#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/futures_config_manager.py

"""
期货配置管理器 - 遵循《本地K线数据使用规范》

功能：
1. 加载期货品种配置（future_config.csv）
2. 提供保证金、手续费、合约乘数等查询接口
3. 支持从 openctp 数据中心定期同步配置（openctp_dc_sync.py）

字段说明（遵循规范）：
    name              品种名称
    code              品种代码（大写）
    exchange          交易所代码
    list_date         挂牌上市日期
    status            交易状态（E=正常）
    trading_hours     连续交易时段
    margin_rate       保证金比率
    quote_unit        报价单位
    tick_size         最小变动价格
    trade_unit        交易单位（TradeUnit枚举）
    limit_rate        涨跌停板幅度
    fee_type          手续费方式（0=按手, 1=按比例）
    fee_rate          手续费率
    close_today_discount  平今折扣率
    forbidden         禁止交易（Y=禁止）
    min_volume        最少交易数量

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 CSV 文件存储配置，便于手工编辑
- 遵循项目数据规范
- 配置由 openctp 数据中心定期同步更新，不再需要临时配置文件
"""

import csv
import re
from pathlib import Path
from typing import Dict, Optional, List
from src.config.settings import settings
from src.core.utils.logger import logger


class FuturesConfigManager:
    """期货配置管理器 - 遵循《本地K线数据使用规范》"""

    def __init__(self):
        """初始化配置管理器，加载期货品种配置"""
        data_root = Path(settings.DATA_ROOT).expanduser()
        self.config_path = data_root / "base" / "future_config.csv"

        # 配置缓存
        self._config: Dict[str, Dict] = {}

        # 加载配置
        self._load_config()

    # ==================== 配置加载 ====================

    def _load_config(self):
        """
        加载期货品种配置文件（future_config.csv）

        配置文件由 openctp 数据中心定期同步维护，
        也可手工编辑。如果文件不存在，系统会发出警告并继续运行。
        """
        if not self.config_path.exists():
            logger.warning(
                f"期货配置文件不存在: {self.config_path}\n"
                f"请确保 {self.config_path} 文件存在，"
                f"或运行 openctp 数据同步: python -m src.config.openctp_dc_sync"
            )
            return

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # 兼容中英文列名，统一大写
                    code = (row.get('code') or row.get('品种代码') or '').strip().upper()
                    if not code:
                        continue
                    self._config[code] = self._parse_row(row)
            logger.info(f"加载期货配置: {len(self._config)} 个品种")
        except Exception as e:
            logger.error(f"加载期货配置失败: {e}")

    # 中英文列名映射（兼容两种格式的 CSV）
    _FIELD_MAP = {
        'name': ('name', '品种名称'),
        'code': ('code', '品种代码'),
        'exchange': ('exchange', '交易所代码'),
        'list_date': ('list_date', '挂牌上市日期'),
        'status': ('status', '交易状态'),
        'trading_hours': ('trading_hours', '连续交易时段'),
        'margin_rate': ('margin_rate', '保证金比率'),
        'quote_unit': ('quote_unit', '报价单位'),
        'tick_size': ('tick_size', '最小变动价格'),
        'trade_unit': ('trade_unit', '交易单位'),
        'limit_rate': ('limit_rate', '涨跌停板幅度'),
        'fee_type': ('fee_type', '手续费方式'),
        'fee_rate': ('fee_rate', '手续费率'),
        'close_today_discount': ('close_today_discount', '平今折扣率'),
        'forbidden': ('forbidden', '禁止交易'),
        'min_volume': ('min_volume', '最少交易数量'),
    }

    def _get_field(self, row: Dict, key: str, default=None):
        """从 CSV 行获取字段值，支持中英文列名"""
        en_key, cn_key = self._FIELD_MAP.get(key, (key, key))
        val = row.get(en_key)
        if val is not None and val != '':
            return val
        val = row.get(cn_key)
        if val is not None and val != '':
            return val
        return default

    def _parse_row(self, row: Dict) -> Dict:
        """解析 CSV 行 - 兼容中英文列名"""
        return {
            'name': self._get_field(row, 'name', ''),
            'code': self._get_field(row, 'code', ''),
            'exchange': self._get_field(row, 'exchange', ''),
            'list_date': self._get_field(row, 'list_date', ''),
            'status': self._get_field(row, 'status', 'E'),
            'trading_hours': self._get_field(row, 'trading_hours', ''),
            'margin_rate': float(self._get_field(row, 'margin_rate', 0.10)),
            'quote_unit': self._get_field(row, 'quote_unit', ''),
            'tick_size': float(self._get_field(row, 'tick_size', 1.0)),
            'trade_unit': self._get_field(row, 'trade_unit', ''),
            'limit_rate': float(self._get_field(row, 'limit_rate', 0.08)),
            'fee_type': int(self._get_field(row, 'fee_type', 0)),
            'fee_rate': float(self._get_field(row, 'fee_rate', 0)),
            'close_today_discount': float(self._get_field(row, 'close_today_discount', 1.0)),
            'forbidden': self._get_field(row, 'forbidden', 'N'),
            'min_volume': int(self._get_field(row, 'min_volume', 1)),
        }

    # ==================== 核心查询接口 ====================

    def _extract_base_code(self, symbol: str) -> str:
        """
        从完整合约代码中提取品种基础代码

        例如：
            rb2401.SHFE -> rb
            IF2401.CFFEX -> IF
            sc2501.INE -> sc

        Args:
            symbol: 完整合约代码

        Returns:
            品种基础代码（去除数字和交易所后缀）
        """
        code = symbol.split('.')[0]
        return re.sub(r'\d+', '', code)

    def get_config(self, symbol: str) -> Optional[Dict]:
        """
        获取期货配置

        Args:
            symbol: 完整合约代码（如 rb2401.SHFE）

        Returns:
            配置字典，如果未找到则返回 None
        """
        base_code = self._extract_base_code(symbol)

        if base_code in self._config:
            return self._config[base_code].copy()

        logger.warning(f"未找到期货配置: {symbol} (base_code={base_code})")
        return None

    def get_config_by_code(self, code: str) -> Optional[Dict]:
        """
        直接通过品种代码获取配置

        Args:
            code: 品种基础代码（如 rb, IF, sc）

        Returns:
            配置字典，如果未找到则返回 None
        """
        if code in self._config:
            return self._config[code].copy()
        return None

    # ==================== 单项查询接口 ====================

    def get_margin_rate(self, symbol: str) -> float:
        """获取保证金比率"""
        config = self.get_config(symbol)
        return config.get('margin_rate', 0.10) if config else 0.10

    def get_fee_rate(self, symbol: str) -> float:
        """获取手续费率"""
        config = self.get_config(symbol)
        return config.get('fee_rate', 0) if config else 0

    def get_fee_type(self, symbol: str) -> int:
        """获取手续费方式（0=按手, 1=按比例）"""
        config = self.get_config(symbol)
        return config.get('fee_type', 0) if config else 0

    def get_tick_size(self, symbol: str) -> float:
        """获取最小变动价格"""
        config = self.get_config(symbol)
        return config.get('tick_size', 1.0) if config else 1.0

    def get_trade_unit(self, symbol: str) -> str:
        """获取交易单位（TradeUnit枚举）"""
        config = self.get_config(symbol)
        return config.get('trade_unit', '') if config else ''

    # ==================== 合约乘数解析 ====================

    def get_contract_multiplier(self, symbol: str) -> int:
        """
        从 trade_unit 解析合约乘数

        TradeUnit 枚举映射表：
            TON1: 1, TON3: 3, TON5: 5, TON10: 10, TON15: 15,
            TON16: 16, TON20: 20, TON30: 30, TON40: 40, TON50: 50,
            TON60: 60, TON100: 100, KJ10: 10, KG15: 15,
            G1000: 1000, B1000: 1000, CM10: 10, CM90: 90,
            SHEET500: 500, P50: 50, P200: 200, P300: 300,
            BY10000: 10000, BY20000: 20000, S100: 100

        Args:
            symbol: 完整合约代码

        Returns:
            合约乘数（默认 10）
        """
        trade_unit = self.get_trade_unit(symbol)

        trade_unit_map = {
            'TON1': 1, 'TON3': 3, 'TON5': 5, 'TON10': 10, 'TON15': 15,
            'TON16': 16, 'TON20': 20, 'TON30': 30, 'TON40': 40, 'TON50': 50,
            'TON60': 60, 'TON100': 100, 'KJ10': 10, 'KG15': 15,
            'G1000': 1000, 'B1000': 1000, 'CM10': 10, 'CM90': 90,
            'SHEET500': 500, 'P50': 50, 'P200': 200, 'P300': 300,
            'BY10000': 10000, 'BY20000': 20000, 'S100': 100,
        }
        return trade_unit_map.get(trade_unit, 10)

    # ==================== 回测专用接口 ====================

    def get_config_for_backtest(self, symbol: str) -> Dict:
        """
        获取回测用配置

        返回包含以下字段的字典：
            - symbol: 合约代码
            - name: 品种名称
            - exchange: 交易所
            - margin_rate: 保证金比率
            - commission: 手续费配置 {type, value}
            - contract_multiplier: 合约乘数
            - price_tick: 最小变动价格
            - trade_unit: 交易单位
            - quote_unit: 报价单位
            - limit_rate: 涨跌停板幅度
            - min_volume: 最小交易数量

        Args:
            symbol: 完整合约代码

        Returns:
            回测配置字典
        """
        config = self.get_config(symbol) or {}

        return {
            'symbol': symbol,
            'name': config.get('name', ''),
            'exchange': config.get('exchange', ''),
            'margin_rate': config.get('margin_rate', 0.10),
            'commission': {
                'type': config.get('fee_type', 0),
                'value': config.get('fee_rate', 0)
            },
            'contract_multiplier': self.get_contract_multiplier(symbol),
            'price_tick': config.get('tick_size', 1.0),
            'trade_unit': config.get('trade_unit', ''),
            'quote_unit': config.get('quote_unit', ''),
            'limit_rate': config.get('limit_rate', 0.08),
            'min_volume': config.get('min_volume', 1),
        }

    def list_all_codes(self) -> List[str]:
        """
        列出所有已配置的品种代码

        Returns:
            品种代码列表（排序）
        """
        return sorted(list(self._config.keys()))