#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/config/futures_config_manager.py
"""
期货配置管理器
"""

import csv
import re
from pathlib import Path
from typing import Dict, Optional, List
from core.utils.logger import logger


class FuturesConfigManager:
    """期货配置管理器"""
    
    def __init__(self, default_config_path: str = "data/futures_config_default.csv",
                 temp_config_path: str = "data/futures_config_temp.csv"):
        self.default_config_path = Path(default_config_path)
        self.temp_config_path = Path(temp_config_path)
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
                    base_code = row.get('base_code', '').strip()
                    if not base_code:
                        continue
                    self.default_config[base_code] = self._parse_row(row)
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
                    base_code = row.get('base_code', '').strip()
                    if not base_code:
                        continue
                    self.temp_config[base_code] = self._parse_row(row)
            logger.info(f"加载临时期货配置: {len(self.temp_config)} 个品种")
        except Exception as e:
            logger.error(f"加载临时配置失败: {e}")
    
    def _parse_row(self, row: Dict) -> Dict:
        """解析 CSV 行"""
        return {
            'name': row.get('name', ''),
            'exchange': row.get('exchange', ''),
            'margin_rate': float(row.get('margin_rate', 0.10)),
            'commission': {
                'type': row.get('commission_type', 'fixed'),
                'value': float(row.get('commission_value', 0)),
                'min': float(row.get('commission_min', 0)) if row.get('commission_min') else None,
                'max': float(row.get('commission_max', 0)) if row.get('commission_max') else None
            },
            'contract_multiplier': int(row.get('contract_multiplier', 10)),
            'price_tick': float(row.get('price_tick', 1.0)),
            'min_order_qty': int(row.get('min_order_qty', 1)),
            'max_price_limit_percent': float(row.get('max_price_limit_percent', 0.08))
        }
    
    def _create_default_template(self):
        """创建默认模板文件"""
        template_data = [
            ['base_code', 'name', 'exchange', 'margin_rate', 'commission_type',
             'commission_value', 'commission_min', 'commission_max',
             'contract_multiplier', 'price_tick', 'min_order_qty', 'max_price_limit_percent'],
            ['rb', '螺纹钢', 'SHFE', '0.10', 'fixed', '5.0', '', '', '10', '1', '1', '0.08'],
            ['m', '豆粕', 'DCE', '0.10', 'fixed', '3.0', '', '', '10', '1', '1', '0.06'],
            ['y', '豆油', 'DCE', '0.10', 'fixed', '2.5', '', '', '10', '2', '1', '0.06'],
            ['i', '铁矿石', 'DCE', '0.12', 'percentage', '0.0001', '', '', '100', '0.5', '1', '0.10'],
            ['ag', '白银', 'SHFE', '0.10', 'fixed', '5.0', '', '', '15', '1', '1', '0.08'],
            ['au', '黄金', 'SHFE', '0.08', 'fixed', '10.0', '', '', '1000', '0.02', '1', '0.06'],
            ['TA', 'PTA', 'CZCE', '0.10', 'fixed', '3.0', '', '', '5', '2', '1', '0.06'],
            ['MA', '甲醇', 'CZCE', '0.10', 'fixed', '2.0', '', '', '10', '1', '1', '0.06'],
            ['SA', '纯碱', 'CZCE', '0.10', 'fixed', '3.5', '', '', '20', '1', '1', '0.08'],
            ['IF', '沪深300', 'CFFEX', '0.12', 'percentage', '0.000023', '', '', '300', '0.2', '1', '0.10'],
            ['IC', '中证500', 'CFFEX', '0.12', 'percentage', '0.000023', '', '', '200', '0.2', '1', '0.10'],
            ['IH', '上证50', 'CFFEX', '0.12', 'percentage', '0.000023', '', '', '300', '0.2', '1', '0.10'],
            ['sc', '原油', 'INE', '0.15', 'fixed', '20.0', '', '', '1000', '0.1', '1', '0.10'],
            ['lc', '碳酸锂', 'GFEX', '0.12', 'fixed', '10.0', '', '', '1', '50', '1', '0.10'],
        ]
        
        self.default_config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.default_config_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(template_data)
        logger.info(f"创建默认期货配置模板: {self.default_config_path}")
    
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
        with open(self.temp_config_path, 'w', encoding='utf-8', newline='') as f:
            fieldnames = ['base_code', 'name', 'exchange', 'margin_rate', 'commission_type',
                         'commission_value', 'commission_min', 'commission_max',
                         'contract_multiplier', 'price_tick', 'min_order_qty', 'max_price_limit_percent']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for base_code, config in self.temp_config.items():
                row = {
                    'base_code': base_code,
                    'name': config.get('name', ''),
                    'exchange': config.get('exchange', ''),
                    'margin_rate': config.get('margin_rate', 0.10),
                    'commission_type': config.get('commission', {}).get('type', 'fixed'),
                    'commission_value': config.get('commission', {}).get('value', 0),
                    'commission_min': config.get('commission', {}).get('min', ''),
                    'commission_max': config.get('commission', {}).get('max', ''),
                    'contract_multiplier': config.get('contract_multiplier', 10),
                    'price_tick': config.get('price_tick', 1.0),
                    'min_order_qty': config.get('min_order_qty', 1),
                    'max_price_limit_percent': config.get('max_price_limit_percent', 0.08)
                }
                writer.writerow(row)
    
    def save_default_config(self):
        """保存默认配置"""
        if not self.default_config:
            return
        
        self.default_config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.default_config_path, 'w', encoding='utf-8', newline='') as f:
            fieldnames = ['base_code', 'name', 'exchange', 'margin_rate', 'commission_type',
                         'commission_value', 'commission_min', 'commission_max',
                         'contract_multiplier', 'price_tick', 'min_order_qty', 'max_price_limit_percent']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for base_code, config in self.default_config.items():
                row = {
                    'base_code': base_code,
                    'name': config.get('name', ''),
                    'exchange': config.get('exchange', ''),
                    'margin_rate': config.get('margin_rate', 0.10),
                    'commission_type': config.get('commission', {}).get('type', 'fixed'),
                    'commission_value': config.get('commission', {}).get('value', 0),
                    'commission_min': config.get('commission', {}).get('min', ''),
                    'commission_max': config.get('commission', {}).get('max', ''),
                    'contract_multiplier': config.get('contract_multiplier', 10),
                    'price_tick': config.get('price_tick', 1.0),
                    'min_order_qty': config.get('min_order_qty', 1),
                    'max_price_limit_percent': config.get('max_price_limit_percent', 0.08)
                }
                writer.writerow(row)
        logger.info(f"保存默认期货配置: {len(self.default_config)} 个品种")
    
    def get_config_for_backtest(self, symbol: str) -> Dict:
        """获取回测用配置"""
        config = self.get_config(symbol) or {}
        return {
            'symbol': symbol,
            'margin_rate': config.get('margin_rate', 0.10),
            'commission': {
                'type': config.get('commission', {}).get('type', 'fixed'),
                'value': config.get('commission', {}).get('value', 0)
            },
            'contract_multiplier': config.get('contract_multiplier', 10),
            'price_tick': config.get('price_tick', 1.0)
        }