#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/config_center.py

import json
import os
from typing import Dict, Optional, List
from pathlib import Path


class ConfigCenter:
    """配置中心"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self.config_file = Path("data/config.json")
        self.default_config = {
            "default_data_source": {
                "futures": "builtin",
                "stock": "builtin"
            },
            "default_trading_source": {
                "futures": "builtin",
                "stock": "builtin"
            },
            "current_data_source": {},
            "current_trading_source": {},
            "source_support": {
                "builtin": {"data": True, "trade": False, "markets": ["futures", "stock"]},
                "tqsdk": {"data": True, "trade": True, "markets": ["futures"]},
                "miniQMT": {"data": True, "trade": True, "markets": ["stock", "fund", "index", "option"]},
                "myquant": {"data": True, "trade": True, "markets": ["stock", "fund"]},
                "joinquant": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "ricequant": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "tushare": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "tickflow": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "tiger": {"data": True, "trade": True, "markets": ["stock"]},
                "futu": {"data": True, "trade": True, "markets": ["stock", "fund"]},
                "ib": {"data": True, "trade": True, "markets": ["stock", "futures", "forex"]},
                "ctp": {"data": False, "trade": True, "markets": ["futures"]},
                "oes": {"data": True, "trade": True, "markets": ["stock"]}
            }
        }
        self._load()

    def _load(self):
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.default_config.update(saved)
            except Exception:
                pass

    def _save(self):
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.default_config, f, indent=2, ensure_ascii=False)

    def get_data_source(self, symbol: str) -> str:
        """获取指定品种的数据源"""
        if symbol in self.default_config["current_data_source"]:
            return self.default_config["current_data_source"][symbol]
        market_type = self._get_market_type(symbol)
        return self.default_config["default_data_source"].get(market_type, "builtin")

    def set_data_source(self, symbol: str, source_name: str):
        """设置指定品种的数据源"""
        if source_name not in self.default_config["source_support"]:
            raise ValueError(f"不支持的数据源: {source_name}")
        if not self.default_config["source_support"][source_name].get("data"):
            raise ValueError(f"{source_name} 不支持数据获取")
        self.default_config["current_data_source"][symbol] = source_name
        self._save()

    def get_trading_source(self, symbol: str) -> str:
        """获取指定品种的交易接口"""
        if symbol in self.default_config["current_trading_source"]:
            return self.default_config["current_trading_source"][symbol]
        market_type = self._get_market_type(symbol)
        return self.default_config["default_trading_source"].get(market_type, "builtin")

    def set_trading_source(self, symbol: str, source_name: str):
        """设置指定品种的交易接口"""
        if source_name not in self.default_config["source_support"]:
            raise ValueError(f"不支持的交易接口: {source_name}")
        if not self.default_config["source_support"][source_name].get("trade"):
            raise ValueError(f"{source_name} 不支持交易执行")
        self.default_config["current_trading_source"][symbol] = source_name
        self._save()

    def get_source_info(self, source_name: str) -> Dict:
        """获取数据源/交易接口的详细信息"""
        return self.default_config["source_support"].get(source_name, {})

    def get_all_sources(self) -> Dict:
        """获取所有可用的数据源和交易接口"""
        return self.default_config["source_support"]

    def _get_market_type(self, symbol: str) -> str:
        """判断品种类型"""
        if '.' not in symbol:
            return "stock"
        exchange = symbol.split('.')[1]
        if exchange in ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']:
            return "futures"
        return "stock"