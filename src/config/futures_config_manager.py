#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/futures_config_manager.py

"""
期货配置管理器 - 遵循《本地K线数据使用规范》
字段说明:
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
        data_root = Path(settings.DATA_ROOT).expanduser()
        self.default_config_path = data_root / "base" / "future_config.csv"
        self.temp_config_path = data_root / "base" / "future_config_temp.csv"
        self.default_config: Dict[str, Dict] = {}
        self.temp_config: Dict[str, Dict] = {}
        self._load_default_config()
        self._load_temp_config()

    def _load_default_config(self):
        """加载默认配置"""
        if not self.default_config_path.exists():
            logger.warning(f"默认配置文件不存在: {self.default_config_path}")
            self._create_default_template()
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
        """加载临时配置"""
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

    def _create_default_template(self):
        """创建默认模板文件 - 严格按照规范"""
        self.default_config_path.parent.mkdir(parents=True, exist_ok=True)

        # 规范定义的列名（英文）
        fieldnames = [
            'name', 'code', 'exchange', 'list_date', 'status',
            'trading_hours', 'margin_rate', 'quote_unit', 'tick_size',
            'trade_unit', 'limit_rate', 'fee_type', 'fee_rate',
            'close_today_discount', 'forbidden', 'min_volume'
        ]

        # 规范定义的品种数据
        rows = [
            ['螺纹钢', 'rb', 'SHFE', '20090327', 'E', '21:00-23:00', '0.10', '元/吨', '1', 'TON10', '0.08', '0', '5.0', '1', 'N', '1'],
            ['豆粕', 'm', 'DCE', '20000717', 'E', '21:00-23:00', '0.10', '元/吨', '1', 'TON10', '0.06', '0', '3.0', '1', 'N', '1'],
            ['豆油', 'y', 'DCE', '20060109', 'E', '21:00-23:00', '0.10', '元/吨', '2', 'TON10', '0.06', '0', '2.5', '1', 'N', '1'],
            ['铁矿石', 'i', 'DCE', '20131018', 'E', '21:00-23:00', '0.12', '元/吨', '0.5', 'TON100', '0.10', '1', '0.0001', '1', 'N', '1'],
            ['白银', 'ag', 'SHFE', '20120510', 'E', '21:00-23:00', '0.10', '元/千克', '1', 'KG15', '0.08', '0', '5.0', '1', 'N', '1'],
            ['黄金', 'au', 'SHFE', '20080109', 'E', '21:00-23:00', '0.08', '元/克', '0.02', 'G1000', '0.06', '0', '10.0', '1', 'N', '1'],
            ['PTA', 'TA', 'CZCE', '20061218', 'E', '21:00-23:00', '0.10', '元/吨', '2', 'TON5', '0.06', '0', '3.0', '1', 'N', '1'],
            ['甲醇', 'MA', 'CZCE', '20111028', 'E', '21:00-23:00', '0.10', '元/吨', '1', 'TON10', '0.06', '0', '2.0', '1', 'N', '1'],
            ['纯碱', 'SA', 'CZCE', '20191206', 'E', '21:00-23:00', '0.10', '元/吨', '1', 'TON20', '0.08', '0', '3.5', '1', 'N', '1'],
            ['沪深300', 'IF', 'CFFEX', '20100416', 'E', '09:30-11:30,13:00-15:00', '0.12', '元/指数点', '0.2', 'P300', '0.10', '1', '0.000023', '1', 'N', '1'],
            ['中证500', 'IC', 'CFFEX', '20150416', 'E', '09:30-11:30,13:00-15:00', '0.12', '元/指数点', '0.2', 'P200', '0.10', '1', '0.000023', '1', 'N', '1'],
            ['上证50', 'IH', 'CFFEX', '20150416', 'E', '09:30-11:30,13:00-15:00', '0.12', '元/指数点', '0.2', 'P300', '0.10', '1', '0.000023', '1', 'N', '1'],
            ['原油', 'sc', 'INE', '20180326', 'E', '21:00-23:00', '0.15', '元/桶', '0.1', 'B1000', '0.10', '0', '20.0', '1', 'N', '1'],
            ['碳酸锂', 'lc', 'GFEX', '20230721', 'E', '21:00-23:00', '0.12', '元/吨', '50', 'TON1', '0.10', '0', '10.0', '1', 'N', '1'],
        ]

        with open(self.default_config_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(fieldnames)
            writer.writerows(rows)

        logger.info(f"创建默认期货配置模板: {self.default_config_path} (共 {len(rows)} 个品种)")

    def _extract_base_code(self, symbol: str) -> str:
        """从完整代码中提取基础代码"""
        code = symbol.split('.')[0]
        return re.sub(r'\d+', '', code)

    def get_config(self, symbol: str) -> Optional[Dict]:
        """获取期货配置"""
        base_code = self._extract_base_code(symbol)

        if base_code in self.temp_config:
            return self.temp_config[base_code].copy()

        if base_code in self.default_config:
            return self.default_config[base_code].copy()

        logger.warning(f"未找到期货配置: {symbol} (base_code={base_code})")
        return None

    def get_config_by_code(self, code: str) -> Optional[Dict]:
        """直接通过品种代码获取配置"""
        if code in self.temp_config:
            return self.temp_config[code].copy()
        if code in self.default_config:
            return self.default_config[code].copy()
        return None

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

    def get_contract_multiplier(self, symbol: str) -> int:
        """从 trade_unit 解析合约乘数"""
        trade_unit = self.get_trade_unit(symbol)
        # 从 TradeUnit 枚举中解析数量
        trade_unit_map = {
            'TON1': 1, 'TON3': 3, 'TON5': 5, 'TON10': 10, 'TON15': 15,
            'TON16': 16, 'TON20': 20, 'TON30': 30, 'TON40': 40, 'TON50': 50,
            'TON60': 60, 'TON100': 100, 'KJ10': 10, 'KG15': 15,
            'G1000': 1000, 'B1000': 1000, 'CM10': 10, 'CM90': 90,
            'SHEET500': 500, 'P50': 50, 'P200': 200, 'P300': 300,
            'BY10000': 10000, 'BY20000': 20000, 'S100': 100,
        }
        return trade_unit_map.get(trade_unit, 10)

    def set_temp_config(self, symbol: str, config: Dict) -> bool:
        """设置临时配置"""
        base_code = self._extract_base_code(symbol)
        self.temp_config[base_code] = config
        self._save_temp_config()
        logger.info(f"设置临时期货配置: {symbol}")
        return True

    def clear_temp_config(self, symbol: Optional[str] = None):
        """清除临时配置"""
        if symbol:
            base_code = self._extract_base_code(symbol)
            if base_code in self.temp_config:
                del self.temp_config[base_code]
        else:
            self.temp_config.clear()
        self._save_temp_config()
        logger.info(f"清除临时期货配置: {symbol or '全部'}")

    def _save_temp_config(self):
        """保存临时配置"""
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

    def save_default_config(self):
        """保存默认配置"""
        if not self.default_config:
            return

        self.default_config_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            'name', 'code', 'exchange', 'list_date', 'status',
            'trading_hours', 'margin_rate', 'quote_unit', 'tick_size',
            'trade_unit', 'limit_rate', 'fee_type', 'fee_rate',
            'close_today_discount', 'forbidden', 'min_volume'
        ]
        with open(self.default_config_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for code, config in self.default_config.items():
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
        logger.info(f"保存默认期货配置: {len(self.default_config)} 个品种")

    def get_config_for_backtest(self, symbol: str) -> Dict:
        """获取回测用配置"""
        config = self.get_config(symbol) or {}
        trade_unit = config.get('trade_unit', 'TON10')
        contract_multiplier = self.get_contract_multiplier(symbol)

        return {
            'symbol': symbol,
            'name': config.get('name', ''),
            'exchange': config.get('exchange', ''),
            'margin_rate': config.get('margin_rate', 0.10),
            'commission': {
                'type': config.get('fee_type', 0),
                'value': config.get('fee_rate', 0)
            },
            'contract_multiplier': contract_multiplier,
            'price_tick': config.get('tick_size', 1.0),
            'trade_unit': trade_unit,
            'quote_unit': config.get('quote_unit', ''),
            'limit_rate': config.get('limit_rate', 0.08),
            'min_volume': config.get('min_volume', 1),
        }

    def list_all_codes(self) -> List[str]:
        """列出所有已配置的品种代码"""
        codes = set(self.default_config.keys())
        codes.update(self.temp_config.keys())
        return sorted(list(codes))