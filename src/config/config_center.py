#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/config_center.py

"""
配置中心

功能：
1. 管理数据源和交易接口的路由配置
2. 支持按品种配置不同的数据源/交易接口
3. 记录当前生效的数据源/交易接口

设计原则：
- 不依赖任何第三方数据源 SDK
- 配置信息持久化到 JSON 文件
- 支持动态切换数据源/交易接口
"""

import json
from pathlib import Path
from typing import Dict, Optional
from src.core.utils.logger import logger


class ConfigCenter:
    """配置中心（单例模式）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        """初始化配置中心"""
        self.config_file = Path("data/config.json")
        self.default_config = {
            "default_data_source": {
                "futures": "sina",        # ★ 默认数据源：新浪实盘（期货）
                "stock": "tencent"        # ★ 默认数据源：腾讯实盘（股票）
            },
            "default_trading_source": {
                "futures": "builtin",
                "stock": "builtin"
            },
            "current_data_source": {},
            "current_trading_source": {},
            # 所有支持的数据源/交易接口信息
            "source_support": {
                "builtin": {"data": True, "trade": False, "markets": ["futures", "stock"]},
                "sina": {"data": True, "trade": False, "markets": ["futures"]},
                "sohu": {"data": True, "trade": False, "markets": ["index"]},
                "tencent": {"data": True, "trade": False, "markets": ["stock", "fund"]},
                "tqsdk": {"data": True, "trade": True, "markets": ["futures"]},
                "ctp": {"data": True, "trade": True, "markets": ["futures"]},
                "xtquant": {"data": True, "trade": True, "markets": ["stock", "fund", "index", "option"]},
                "myquant": {"data": True, "trade": True, "markets": ["stock", "futures"]},
                "joinquant": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "ricequant": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "tushare": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "akshare": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "tickflow": {"data": True, "trade": False, "markets": ["stock", "futures"]},
                "tiger": {"data": True, "trade": True, "markets": ["stock"]},
                "futu": {"data": True, "trade": True, "markets": ["stock", "fund"]},
                "ib": {"data": True, "trade": True, "markets": ["stock", "futures", "forex"]},
                "oes": {"data": True, "trade": True, "markets": ["stock"]}
            }
        }
        self._load()

    def _load(self):
        """从文件加载配置"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.default_config.update(saved)
            except Exception as e:
                logger.warning(f"加载配置失败: {e}")

    def _save(self):
        """保存配置到文件"""
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.default_config, f, indent=2, ensure_ascii=False)

    # ==================== 数据源配置 ====================

    def get_data_source(self, symbol: str) -> str:
        """
        获取指定品种的数据源

        Args:
            symbol: 品种代码

        Returns:
            数据源名称
        """
        if symbol in self.default_config["current_data_source"]:
            return self.default_config["current_data_source"][symbol]

        market_type = self._get_market_type(symbol)
        return self.default_config["default_data_source"].get(market_type, "builtin")

    def set_data_source(self, symbol: str, source_name: str):
        """
        设置指定品种的数据源

        Args:
            symbol: 品种代码
            source_name: 数据源名称

        Raises:
            ValueError: 不支持的数据源或不支持数据获取
        """
        if source_name not in self.default_config["source_support"]:
            raise ValueError(f"不支持的数据源: {source_name}")

        if not self.default_config["source_support"][source_name].get("data"):
            raise ValueError(f"{source_name} 不支持数据获取")

        self.default_config["current_data_source"][symbol] = source_name
        self._save()

    def get_trading_source(self, symbol: str) -> str:
        """
        获取指定品种的交易接口

        Args:
            symbol: 品种代码

        Returns:
            交易接口名称
        """
        if symbol in self.default_config["current_trading_source"]:
            return self.default_config["current_trading_source"][symbol]

        market_type = self._get_market_type(symbol)
        return self.default_config["default_trading_source"].get(market_type, "builtin")

    def set_trading_source(self, symbol: str, source_name: str):
        """
        设置指定品种的交易接口

        Args:
            symbol: 品种代码
            source_name: 交易接口名称

        Raises:
            ValueError: 不支持的交易接口或不支持交易执行
        """
        if source_name not in self.default_config["source_support"]:
            raise ValueError(f"不支持的交易接口: {source_name}")

        if not self.default_config["source_support"][source_name].get("trade"):
            raise ValueError(f"{source_name} 不支持交易执行")

        self.default_config["current_trading_source"][symbol] = source_name
        self._save()

    # ==================== 查询接口 ====================

    def get_source_info(self, source_name: str) -> Dict:
        """
        获取数据源/交易接口的详细信息

        Args:
            source_name: 数据源/交易接口名称

        Returns:
            包含 data, trade, markets 等字段的字典
        """
        return self.default_config["source_support"].get(source_name, {})

    def get_all_sources(self) -> Dict:
        """获取所有可用的数据源和交易接口"""
        return self.default_config["source_support"]

    # ==================== 辅助方法 ====================

    def _get_market_type(self, symbol: str) -> str:
        """
        判断品种类型（期货/股票）

        Args:
            symbol: 品种代码

        Returns:
            'futures' 或 'stock'
        """
        # 1. 带交易所后缀的格式: jm.DCE, rb2501.SHFE
        if '.' in symbol:
            exchange = symbol.split('.')[1].upper()
            futures_exchanges = ['SHFE', 'DCE', 'CZCE', 'CFFEX', 'INE', 'GFEX']
            if exchange in futures_exchanges:
                return "futures"
            return "stock"

        # 2. 纯代码格式: jm, jm09, jm2609, rb2501
        # 期货合约代码特征: 纯字母(品种) 或 字母+数字(合约)
        import re
        # 匹配: 纯字母(jm) 或 字母+2-4位数字(jm09, jm2609, rb2501)
        if re.match(r'^[a-zA-Z]+(\d{2,4})?$', symbol):
            # 检查是否在期货品种列表中（大小写不敏感）
            try:
                from src.config.futures_config_manager import FuturesConfigManager
                manager = FuturesConfigManager()
                prod_code = re.match(r'^([a-zA-Z]+)', symbol).group(1).upper()
                # 尝试大写和原始大小写
                if manager.get_config(prod_code) or manager.get_config(symbol.upper()):
                    return "futures"
            except Exception:
                pass

        return "stock"