#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/execution/executor_factory.py

"""
交易执行器工厂 - 自动懒加载

设计原则（核心）：
1. 启动时不加载任何第三方执行器
2. 第三方执行器在首次调用时动态加载
3. 加载失败时抛出明确错误
4. 不调用任何第三方认证功能（login/connect）

懒加载机制：
- _executor_imports: 记录所有执行器的模块路径和类名
- _ensure_executor_loaded(): 首次调用时动态导入
- 使用 __import__() 实现运行时加载
"""

from typing import Dict, Optional, Type, List, Tuple
from src.core.execution.base_executor import BaseExecutor
from src.core.utils.logger import logger


class ExecutorFactory:
    """交易执行器工厂（自动懒加载）"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if ExecutorFactory._initialized:
            return
        ExecutorFactory._initialized = True

        # 已创建的执行器实例缓存
        self._executors: Dict[str, BaseExecutor] = {}

        # 已加载的执行器类（动态加载后注册）
        self._executor_classes: Dict[str, Type] = {}

        # 执行器配置（模块路径, 类名）
        self._executor_imports: List[Tuple[str, str, str]] = []

        # 配置所有可用的执行器（仅记录配置，不实际导入）
        self._configure_executors()

        logger.debug("执行器工厂初始化完成（懒加载模式）")

    def _configure_executors(self):
        """配置所有可用的执行器（仅记录导入路径，不实际导入）"""
        self._executor_imports = [
            ('myquant', 'src.core.execution.myquant_executor', 'MyQuantExecutor'),
            ('tqsdk', 'src.core.execution.tqsdk_executor', 'TqSdkExecutor'),
            ('ctp', 'src.core.execution.ctp_executor', 'CTPExecutor'),
            ('xtquant', 'src.core.execution.xtquant_executor', 'XtQuantExecutor'),
            ('tiger', 'src.core.execution.tiger_executor', 'TigerExecutor'),
            ('futu', 'src.core.execution.futu_executor', 'FutuExecutor'),
            ('ib', 'src.core.execution.ib_executor', 'IBExecutor'),
            ('oes', 'src.core.execution.oes_executor', 'OESExecutor'),
        ]

    def _load_executor(self, name: str, module_path: str, class_name: str) -> bool:
        """
        动态加载执行器

        使用 __import__ 实现运行时导入，仅在首次调用时执行。
        如果导入失败（缺少依赖），记录警告并返回 False。

        Args:
            name: 执行器名称
            module_path: 模块路径
            class_name: 类名

        Returns:
            True: 加载成功
            False: 加载失败（缺少依赖或其他错误）
        """
        try:
            module = __import__(module_path, fromlist=[class_name])
            executor_class = getattr(module, class_name)
            self._executor_classes[name] = executor_class
            logger.debug(f"交易执行器已加载: {name}")
            return True
        except ImportError as e:
            logger.debug(f"交易执行器 {name} 不可用（缺少依赖: {e}）")
            return False
        except Exception as e:
            logger.warning(f"交易执行器 {name} 加载失败: {e}")
            return False

    def _ensure_executor_loaded(self, name: str):
        """
        确保指定执行器已加载

        如果未加载，尝试动态加载。
        如果加载失败，保留在未加载状态。

        Args:
            name: 执行器名称
        """
        if name in self._executor_classes:
            return

        for exec_name, module_path, class_name in self._executor_imports:
            if exec_name == name:
                self._load_executor(name, module_path, class_name)
                return

        logger.warning(f"未找到交易执行器配置: {name}")

    def get_executor(self, symbol: str) -> BaseExecutor:
        """
        获取交易执行器实例

        首次调用时会触发执行器的动态加载。
        如果指定的执行器不可用，抛出明确错误。

        Args:
            symbol: 品种代码

        Returns:
            交易执行器实例

        Raises:
            ValueError: 执行器不可用
        """
        from src.config.config_center import ConfigCenter
        config = ConfigCenter()
        source_name = config.get_trading_source(symbol)

        # 确保执行器已加载
        self._ensure_executor_loaded(source_name)

        # 如果指定的执行器不可用，抛出错误
        if source_name not in self._executor_classes:
            raise ValueError(f"交易执行器不可用: {source_name}")

        return self._get_executor(source_name, symbol)

    def _get_executor(self, source_name: str, symbol: Optional[str] = None) -> BaseExecutor:
        """
        获取或创建执行器实例

        注意：实例化时会触发执行器的 __init__，可能包含认证逻辑。
        但这是用户主动调用时发生的，不是系统启动时。

        Args:
            source_name: 执行器名称
            symbol: 品种代码（用于日志）

        Returns:
            交易执行器实例

        Raises:
            ValueError: 执行器创建失败
        """
        if source_name not in self._executors:
            if source_name not in self._executor_classes:
                raise ValueError(f"交易执行器未注册: {source_name}")

            # 再次尝试加载
            self._ensure_executor_loaded(source_name)

            if source_name not in self._executor_classes:
                raise ValueError(f"交易执行器未注册: {source_name}")

            try:
                # ★ 实例化执行器（此时才触发认证）
                self._executors[source_name] = self._executor_classes[source_name]()
                logger.info(f"交易执行器实例已创建: {source_name}")
            except Exception as e:
                logger.error(f"创建交易执行器 {source_name} 失败: {e}")
                raise ValueError(f"创建交易执行器失败: {e}")

        return self._executors[source_name]

    def create_executor_with_config(self, executor_type: str, config: Dict) -> Optional[BaseExecutor]:
        """
        使用交易接口配置创建执行器实例（支持同一类型多种配置）

        与 _get_executor 不同，此方法每次都创建新实例，
        适用于不同配置的执行器（如不同券商的CTP）。

        Args:
            executor_type: 执行器类型（ctp/tqsdk/xtquant等）
            config: 交易接口配置字典，来自 trading_interface_configs 表
                - executor_type: 执行器类型
                - extra_config: 额外配置JSON (broker_id, td_address, password等)
                - third_party_config_id: 第三方凭证配置ID

        Returns:
            执行器实例，或 None
        """
        self._ensure_executor_loaded(executor_type)

        if executor_type not in self._executor_classes:
            logger.warning(f"执行器类型不存在或未加载: {executor_type}")
            return None

        try:
            executor_class = self._executor_classes[executor_type]

            # 构建初始化参数
            kwargs = {}
            extra = config.get('extra_config', {}) if config else {}
            if isinstance(extra, str):
                import json
                try:
                    extra = json.loads(extra)
                except (json.JSONDecodeError, TypeError):
                    extra = {}

            # 如果有关联的第三方凭证配置，加载加密凭据
            third_party_id = config.get('third_party_config_id') if config else None
            if third_party_id:
                try:
                    from src.core.storage.database import db_manager
                    tp_configs = db_manager.list_third_party_configs()
                    for tp in tp_configs:
                        if tp.get('id') == third_party_id:
                            import json
                            config_data = tp.get('config_data', '{}')
                            if isinstance(config_data, str):
                                try:
                                    creds = json.loads(config_data)
                                except (json.JSONDecodeError, TypeError):
                                    creds = {}
                            else:
                                creds = config_data
                            # 将凭据合并到 extra
                            extra.update(creds)
                            break
                except Exception as e:
                    logger.debug(f"加载第三方凭证失败 [{third_party_id}]: {e}")

            # 按执行器类型设置参数
            if executor_type == 'ctp':
                kwargs['config'] = extra
            elif executor_type == 'tqsdk':
                kwargs['username'] = extra.get('username', extra.get('user_id', ''))
                kwargs['password'] = extra.get('password', '')
                kwargs['account_id'] = extra.get('account_id', '')
                kwargs['sim_mode'] = (config.get('account_mode', '') == 'external_sim' if config else True)
            elif executor_type == 'xtquant':
                kwargs['account_id'] = extra.get('account_id', extra.get('account_number', ''))
                kwargs['password'] = extra.get('password', '')
            else:
                kwargs['config'] = extra

            executor = executor_class(**kwargs)
            logger.info(f"交易执行器实例已创建: {executor_type} (config={config.get('config_name', '') if config else ''})")
            return executor
        except Exception as e:
            logger.error(f"创建交易执行器实例失败 [{executor_type}]: {e}")
            return None

    def get_all_available_executors(self) -> Dict[str, bool]:
        """
        获取所有执行器的可用性状态

        Returns:
            {name: is_available}
        """
        result = {}
        for name, module_path, class_name in self._executor_imports:
            try:
                module = __import__(module_path, fromlist=[class_name])
                getattr(module, class_name)
                result[name] = True
            except Exception:
                result[name] = False
        return result


# 全局单例
executor_factory = ExecutorFactory()