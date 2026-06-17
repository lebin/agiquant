#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/data/data_source_factory.py

from typing import Dict, Optional
from config.config_center import ConfigCenter  # 修正：从根目录 config 导入
from core.data.base_data_source import BaseDataSource
from core.utils.logger import logger


class DataSourceFactory:
    """数据源工厂"""
    
    def __init__(self):
        self.config = ConfigCenter()
        self._sources = {}
        self._source_classes = {}
        
    def register_source(self, name: str, source_class):
        """注册数据源类"""
        self._source_classes[name] = source_class
        logger.info(f"数据源已注册: {name}")
        
    def get_data_source(self, symbol: str) -> BaseDataSource:
        """获取数据源实例"""
        source_name = self.config.get_data_source(symbol)
        return self._get_source(source_name, symbol)
        
    def _get_source(self, source_name: str, symbol: Optional[str] = None) -> BaseDataSource:
        if source_name not in self._sources:
            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")
            self._sources[source_name] = self._source_classes[source_name]()
        return self._sources[source_name]
        
    def get_all_sources(self) -> Dict:
        """获取所有数据源信息"""
        result = {}
        for name in self._source_classes.keys():
            result[name] = self.config.get_source_info(name)
        return result