#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/data_source_factory.py

"""
数据源工厂 - 自动懒加载
首次调用时自动扫描并注册所有可用的数据源适配器
"""

from typing import Dict, Optional, Type, List, Tuple
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class DataSourceFactory:
    """数据源工厂（自动懒加载）"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if DataSourceFactory._initialized:
            return
        DataSourceFactory._initialized = True

        self._sources: Dict[str, BaseDataSource] = {}
        self._source_classes: Dict[str, Type] = {}
        self._adapter_imports: List[Tuple[str, str, str]] = []

        # 注册内置数据源（无需第三方依赖）
        self._register_builtin()

        # 配置所有可用的适配器（仅记录配置，不实际导入）
        self._configure_adapters()

        logger.debug("数据源工厂初始化完成（懒加载模式）")

    def _register_builtin(self):
        """注册内置数据源（无需第三方依赖）"""
        from src.core.data.builtin_adapter import BuiltinDataSource
        self._source_classes['builtin'] = BuiltinDataSource
        logger.debug("内置数据源已注册")

    def _configure_adapters(self):
        """配置所有可用的适配器（仅记录导入路径，不实际导入）"""
        adapters = [
            ('tqsdk', 'src.core.data.tqsdk_adapter', 'TqSdkDataSource'),
            ('xtquant', 'src.core.data.xtquant_adapter', 'XtQuantDataSource'),
            ('ctp', 'src.core.data.ctp_adapter', 'CTPDataSource'),
            ('myquant', 'src.core.data.myquant_adapter', 'MyQuantDataSource'),
            ('joinquant', 'src.core.data.joinquant_adapter', 'JoinQuantDataSource'),
            ('ricequant', 'src.core.data.ricequant_adapter', 'RiceQuantDataSource'),
            ('tushare', 'src.core.data.tushare_adapter', 'TushareDataSource'),
            ('tickflow', 'src.core.data.tickflow_adapter', 'TickFlowDataSource'),
            ('tiger', 'src.core.data.tiger_adapter', 'TigerDataSource'),
            ('futu', 'src.core.data.futu_adapter', 'FutuDataSource'),
            ('ib', 'src.core.data.ib_adapter', 'IBDataSource'),
            ('oes', 'src.core.data.oes_adapter', 'OESAdapter'),
        ]
        self._adapter_imports = adapters

    def _load_adapter(self, name: str, module_path: str, class_name: str) -> bool:
        """
        动态加载适配器
        返回 True 表示加载成功，False 表示失败
        """
        try:
            module = __import__(module_path, fromlist=[class_name])
            adapter_class = getattr(module, class_name)
            self._source_classes[name] = adapter_class
            logger.debug(f"数据源适配器已加载: {name}")
            return True
        except ImportError as e:
            logger.debug(f"数据源适配器 {name} 不可用（缺少依赖: {e}）")
            return False
        except Exception as e:
            logger.warning(f"数据源适配器 {name} 加载失败: {e}")
            return False

    def _ensure_adapter_loaded(self, name: str):
        """
        确保指定适配器已加载
        如果未加载，尝试动态加载
        """
        if name in self._source_classes:
            return

        # 查找适配器配置
        for adapter_name, module_path, class_name in self._adapter_imports:
            if adapter_name == name:
                self._load_adapter(name, module_path, class_name)
                return

        # 未找到配置
        logger.warning(f"未找到数据源适配器配置: {name}")

    def get_data_source(self, symbol: str) -> BaseDataSource:
        """
        获取数据源实例（自动选择可用的）
        首次调用时会触发适配器的动态加载
        """
        from src.config.config_center import ConfigCenter
        config = ConfigCenter()
        source_name = config.get_data_source(symbol)

        # 确保适配器已加载
        self._ensure_adapter_loaded(source_name)

        # 如果指定的数据源不可用，回退到内置数据源
        if source_name not in self._source_classes:
            logger.warning(f"数据源 {source_name} 不可用，回退到内置数据源")
            source_name = 'builtin'

        return self._get_source(source_name, symbol)

    def _get_source(self, source_name: str, symbol: Optional[str] = None) -> BaseDataSource:
        """获取或创建数据源实例"""
        if source_name not in self._sources:
            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")

            # 再次尝试加载（如果是内置数据源，已在 __init__ 中注册）
            self._ensure_adapter_loaded(source_name)

            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")

            try:
                self._sources[source_name] = self._source_classes[source_name]()
                logger.info(f"数据源实例已创建: {source_name}")
            except Exception as e:
                logger.error(f"创建数据源 {source_name} 失败: {e}")
                # 回退到内置数据源
                if source_name != 'builtin':
                    return self._get_source('builtin', symbol)
                raise

        return self._sources[source_name]

    def get_all_available_sources(self) -> Dict[str, bool]:
        """
        获取所有数据源的可用性状态
        返回 {name: is_available}
        """
        result = {'builtin': True}
        for name, module_path, class_name in self._adapter_imports:
            try:
                module = __import__(module_path, fromlist=[class_name])
                getattr(module, class_name)
                result[name] = True
            except Exception:
                result[name] = False
        return result


# 全局单例
data_source_factory = DataSourceFactory()