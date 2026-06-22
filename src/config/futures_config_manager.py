#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/futures_config_manager.py

"""
期货配置管理器 - 遵循《本地K线数据使用规范》

功能：
1. 加载期货品种默认配置（future_config.csv）
2. 支持临时配置覆盖（futures_config_temp.csv）
3. 提供保证金、手续费、合约乘数等查询接口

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
- 配置文件由项目提供（future_config.csv），不自动生成模板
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
        """初始化配置管理器，加载默认配置和临时配置"""
        data_root = Path(settings.DATA_ROOT).expanduser()
        self.default_config_path = data_root / "base" / "future_config.csv"
        self.temp_config_path = data_root / "base" / "futures_config_temp.csv"

        # 配置缓存
        self.default_config: Dict[str, Dict] = {}
        self.temp_config: Dict[str, Dict] = {}

        # 加载配置
        self._load_default_config()
        self._load_temp_config()

    # ==================== 配置加载 ====================

    def _load_default_config(self):
        """
        加载默认配置文件（future_config.csv）

        注意：此文件由项目提供，包含所有期货品种的完整配置。
        如果文件不存在，系统会发出警告并继续运行（使用空配置）。
        """
        if not self.default_config_path.exists():
            logger.warning(
                f"默认配置文件不存在: {self.default_config_path}\n"
                f"请确保 {self.default_config_path} 文件存在，"
                f"或从项目模板复制到数据目录。"
            )
            return

        try:
            with open(self.default_config_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('code', '').strip()
                    if not code:
                        continue
                    self.default_config[code] = self._parse_row(row)
            logger.info(f"加载默认期货配置: {len(self.default_config)} 个品种")
        except Exception as e:
            logger.error(f"加载默认配置失败: {e}")

    def _load_temp_config(self):
        """加载临时配置文件（运行时覆盖，futures_config_temp.csv）"""
        if not self.temp_config_path.exists():
            return

        try:
            with open(self.temp_config_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    code = row.get('code', '').strip()
                    if not code:
                        continue
                    self.temp_config[code] = self._parse_row(row)
            logger.info(f"加载临时期货配置: {len(self.temp_config)} 个品种")
        except Exception as e:
            logger.error(f"加载临时配置失败: {e}")

    def _parse_row(self, row: Dict) -> Dict:
        """解析 CSV 行 - 严格按照规范字段"""
        return {
            'name': row.get('name', ''),
            'code': row.get('code', ''),
            'exchange': row.get('exchange', ''),
            'list_date': row.get('list_date', ''),
            'status': row.get('status', 'E'),
            'trading_hours': row.get('trading_hours', ''),
            'margin_rate': float(row.get('margin_rate', 0.10)),
            'quote_unit': row.get('quote_unit', ''),
            'tick_size': float(row.get('tick_size', 1.0)),
            'trade_unit': row.get('trade_unit', ''),
            'limit_rate': float(row.get('limit_rate', 0.08)),
            'fee_type': int(row.get('fee_type', 0)),
            'fee_rate': float(row.get('fee_rate', 0)),
            'close_today_discount': float(row.get('close_today_discount', 1.0)),
            'forbidden': row.get('forbidden', 'N'),
            'min_volume': int(row.get('min_volume', 1)),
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
        获取期货配置（优先使用临时配置，回退到默认配置）

        Args:
            symbol: 完整合约代码（如 rb2401.SHFE）

        Returns:
            配置字典，如果未找到则返回 None
        """
        base_code = self._extract_base_code(symbol)

        # 优先使用临时配置（运行时覆盖）
        if base_code in self.temp_config:
            return self.temp_config[base_code].copy()

        # 回退到默认配置
        if base_code in self.default_config:
            return self.default_config[base_code].copy()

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
        if code in self.temp_config:
            return self.temp_config[code].copy()
        if code in self.default_config:
            return self.default_config[code].copy()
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

    # ==================== 配置管理 ====================

    def set_temp_config(self, symbol: str, config: Dict) -> bool:
        """
        设置临时配置（运行时覆盖）

        Args:
            symbol: 完整合约代码
            config: 配置字典

        Returns:
            True: 设置成功
        """
        base_code = self._extract_base_code(symbol)
        self.temp_config[base_code] = config
        self._save_temp_config()
        logger.info(f"设置临时期货配置: {symbol}")
        return True

    def clear_temp_config(self, symbol: Optional[str] = None):
        """
        清除临时配置

        Args:
            symbol: 要清除的合约代码，如果为 None 则清除所有
        """
        if symbol:
            base_code = self._extract_base_code(symbol)
            if base_code in self.temp_config:
                del self.temp_config[base_code]
        else:
            self.temp_config.clear()
        self._save_temp_config()
        logger.info(f"清除临时期货配置: {symbol or '全部'}")

    def _save_temp_config(self):
        """保存临时配置到 CSV 文件（futures_config_temp.csv）"""
        if not self.temp_config:
            if self.temp_config_path.exists():
                self.temp_config_path.unlink()
            return

        self.temp_config_path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            'name', 'code', 'exchange', 'list_date', 'status',
            'trading_hours', 'margin_rate', 'quote_unit', 'tick_size',
            'trade_unit', 'limit_rate', 'fee_type', 'fee_rate',
            'close_today_discount', 'forbidden', 'min_volume'
        ]

        with open(self.temp_config_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for code, config in self.temp_config.items():
                row = {
                    'name': config.get('name', ''),
                    'code': code,
                    'exchange': config.get('exchange', ''),
                    'list_date': config.get('list_date', ''),
                    'status': config.get('status', 'E'),
                    'trading_hours': config.get('trading_hours', ''),
                    'margin_rate': config.get('margin_rate', 0.10),
                    'quote_unit': config.get('quote_unit', ''),
                    'tick_size': config.get('tick_size', 1.0),
                    'trade_unit': config.get('trade_unit', ''),
                    'limit_rate': config.get('limit_rate', 0.08),
                    'fee_type': config.get('fee_type', 0),
                    'fee_rate': config.get('fee_rate', 0),
                    'close_today_discount': config.get('close_today_discount', 1.0),
                    'forbidden': config.get('forbidden', 'N'),
                    'min_volume': config.get('min_volume', 1),
                }
                writer.writerow(row)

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
            品种代码列表（去重后排序）
        """
        codes = set(self.default_config.keys())
        codes.update(self.temp_config.keys())
        return sorted(list(codes))