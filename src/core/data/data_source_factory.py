#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/data_source_factory.py

"""
数据源工厂 - 自动懒加载

设计原则（核心）：
1. 启动时只注册内置数据源（无第三方依赖）
2. 第三方数据源适配器在首次调用时动态加载
3. 加载失败时自动回退到内置数据源
4. 不调用任何第三方认证功能（login/connect）

懒加载机制：
- _adapter_imports: 记录所有适配器的模块路径和类名
- _ensure_adapter_loaded(): 首次调用时动态导入
- 使用 __import__() 实现运行时加载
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

        # 已创建的数据源实例缓存
        self._sources: Dict[str, BaseDataSource] = {}

        # 已加载的数据源类（动态加载后注册）
        self._source_classes: Dict[str, Type] = {}

        # 适配器配置（模块路径, 类名）
        self._adapter_imports: List[Tuple[str, str, str]] = []

        # 注册内置数据源（无需第三方依赖）
        self._register_builtin()

        # 配置所有可用的适配器（仅记录配置，不实际导入）
        self._configure_adapters()

        logger.debug("数据源工厂初始化完成（懒加载模式）")

    def _register_builtin(self):
        """注册内置数据源（无第三方依赖）"""
        from src.core.data.builtin_adapter import BuiltinDataSource
        self._source_classes['builtin'] = BuiltinDataSource
        logger.debug("内置数据源已注册")

    def _configure_adapters(self):
        """
        配置所有可用的适配器（仅记录导入路径，不实际导入）

        ★ myquant: 掘金量化（gm），使用 token 认证
        ★ joinquant: JoinQuant，使用 username+password 认证
        ★ ricequant: RiceQuant，使用 license 认证
        """
        self._adapter_imports = [
            # ★ 掘金量化（gm token 认证）
            ('myquant', 'src.core.data.myquant_adapter', 'MyQuantDataSource'),
            # ★ JoinQuant（username+password）
            ('joinquant', 'src.core.data.joinquant_adapter', 'JoinQuantDataSource'),
            # ★ RiceQuant（license）
            ('ricequant', 'src.core.data.ricequant_adapter', 'RiceQuantDataSource'),
            # 其他数据源
            ('tqsdk', 'src.core.data.tqsdk_adapter', 'TqSdkDataSource'),
            ('xtquant', 'src.core.data.xtquant_adapter', 'XtQuantDataSource'),
            ('ctp', 'src.core.data.ctp_adapter', 'CTPDataSource'),
            ('tushare', 'src.core.data.tushare_adapter', 'TushareDataSource'),
            ('akshare', 'src.core.data.akshare_adapter', 'AKShareDataSource'),
            ('tickflow', 'src.core.data.tickflow_adapter', 'TickFlowDataSource'),
            ('tiger', 'src.core.data.tiger_adapter', 'TigerDataSource'),
            ('futu', 'src.core.data.futu_adapter', 'FutuDataSource'),
            ('ib', 'src.core.data.ib_adapter', 'IBDataSource'),
            ('oes', 'src.core.data.oes_adapter', 'OESAdapter'),
        ]

    def _load_adapter(self, name: str, module_path: str, class_name: str) -> bool:
        """
        动态加载适配器

        使用 __import__ 实现运行时导入，仅在首次调用时执行。
        如果导入失败（缺少依赖），记录警告并返回 False。

        Args:
            name: 适配器名称
            module_path: 模块路径
            class_name: 类名

        Returns:
            True: 加载成功
            False: 加载失败（缺少依赖或其他错误）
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

        如果未加载，尝试动态加载。
        如果加载失败，保留在未加载状态，后续调用时回退到内置数据源。

        Args:
            name: 适配器名称
        """
        if name in self._source_classes:
            return

        for adapter_name, module_path, class_name in self._adapter_imports:
            if adapter_name == name:
                self._load_adapter(name, module_path, class_name)
                return

        logger.warning(f"未找到数据源适配器配置: {name}")

    def get_data_source(self, symbol: str) -> BaseDataSource:
        """
        获取数据源实例（自动选择可用的）

        首次调用时会触发适配器的动态加载。
        如果指定的数据源不可用，自动回退到内置数据源。

        Args:
            symbol: 品种代码

        Returns:
            数据源实例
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
        """
        获取或创建数据源实例

        注意：实例化时会触发适配器的 __init__，可能包含认证逻辑。
        但这是用户主动调用时发生的，不是系统启动时。

        Args:
            source_name: 数据源名称
            symbol: 品种代码（用于日志）

        Returns:
            数据源实例
        """
        if source_name not in self._sources:
            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")

            # 再次尝试加载（如果是内置数据源，已在 __init__ 中注册）
            self._ensure_adapter_loaded(source_name)

            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")

            try:
                # ★ 实例化适配器（此时才触发认证）
                self._sources[source_name] = self._source_classes[source_name]()
                logger.info(f"数据源实例已创建: {source_name}")
            except Exception as e:
                logger.error(f"创建数据源 {source_name} 失败: {e}")
                # 回退到内置数据源
                if source_name != 'builtin':
                    logger.warning(f"回退到内置数据源")
                    return self._get_source('builtin', symbol)
                raise

        return self._sources[source_name]

    def get_all_available_sources(self) -> Dict[str, bool]:
        """
        获取所有数据源的可用性状态

        注意：此方法会尝试加载所有适配器，但不会实例化它们。

        Returns:
            {name: is_available}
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