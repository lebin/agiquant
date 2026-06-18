#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/data_source_factory.py

from typing import Dict, Optional
from src.config.config_center import ConfigCenter
from src.core.data.base_data_source import BaseDataSource
from src.core.data.builtin_adapter import BuiltinDataSource
from src.core.utils.logger import logger


class DataSourceFactory:
    """数据源工厂"""

    def __init__(self):
        self.config = ConfigCenter()
        self._sources = {}
        self._source_classes = {}
        self._register_builtin()

    def _register_builtin(self):
        """注册内置数据源（默认启用）"""
        from src.core.data.builtin_adapter import BuiltinDataSource
        self._source_classes['builtin'] = BuiltinDataSource
        self._sources['builtin'] = BuiltinDataSource()
        logger.info("内置数据源已注册为默认数据源")

    def register_source(self, name: str, source_class):
        """注册数据源类"""
        self._source_classes[name] = source_class
        logger.info(f"数据源已注册: {name}")

    def get_data_source(self, symbol: str) -> BaseDataSource:
        """获取数据源实例"""
        source_name = self.config.get_data_source(symbol)
        if not source_name or source_name not in self._source_classes:
            source_name = 'builtin'
            logger.info(f"使用内置数据源（回退）: {symbol}")

        return self._get_source(source_name, symbol)

    def _get_source(self, source_name: str, symbol: Optional[str] = None) -> BaseDataSource:
        if source_name not in self._sources:
            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")
            try:
                self._sources[source_name] = self._source_classes[source_name]()
            except ImportError as e:
                raise ImportError(
                    f"无法加载数据源 '{source_name}'，请安装: pip install agiquant[data]"
                ) from e
        return self._sources[source_name]

    def get_all_sources(self) -> Dict:
        """获取所有数据源信息"""
        result = {}
        for name in self._source_classes.keys():
            result[name] = self.config.get_source_info(name)
        return result