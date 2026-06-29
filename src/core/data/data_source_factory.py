#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/data/data_source_factory.py

"""
数据源工厂 - 自动懒加载 + 认证感知可用性

设计原则（核心）：
1. 所有数据源默认注册，无需区分"注册"和"未注册"
2. 可用性由以下因素决定：
   a. Python 包是否已安装（import 检查）
   b. 是否需要登录认证 → 是否已配置认证信息（.env）
   c. 网络可达性（由 MarketDataGateway 健康检查负责）
3. 启动时只注册内置数据源（无第三方依赖）
4. 第三方数据源适配器在首次调用时动态加载
5. 加载失败时自动回退到内置数据源
6. 不调用任何第三方认证功能（login/connect）

数据源分类：
- 无需认证（开箱即用）：builtin, akshare, tickflow, sina*, sohu*, tencent*
  (* sina/sohu/tencent 走原生 HTTP 路径，不经过工厂)
- 需要认证（配置后可用）：tqsdk, ctp, myquant, joinquant, ricequant, 
                         xtquant, tushare, tiger, futu, ib, oes
"""

from typing import Any, Dict, Optional, Type, List, Tuple
from src.core.data.base_data_source import BaseDataSource
from src.core.utils.logger import logger


class DataSourceFactory:
    """数据源工厂（自动懒加载 + 认证感知可用性）"""

    _instance = None
    _initialized = False

    # ==================== 认证需求映射 ====================
    # key=数据源名, value=(是否需要认证, [settings中需检查的属性名列表])
    _AUTH_REQUIREMENTS: Dict[str, Tuple[bool, List[str]]] = {
        # ---- 无需认证（开箱即用） ----
        'builtin':   (False, []),
        'akshare':   (False, []),     # 免费开源，无需注册
        'tickflow':  (False, []),     # 开源数据流，无需认证

        # ---- 需要认证（配置 .env 后可用） ----
        'tqsdk':     (True, ['TQ_USERNAME', 'TQ_PASSWORD']),
        'ctp':       (True, ['CTP_USER_ID', 'CTP_PASSWORD', 'CTP_BROKER_ID']),
        'myquant':   (True, ['GM_TOKEN']),
        'joinquant': (True, ['JQ_USERNAME', 'JQ_PASSWORD']),
        'ricequant': (True, ['RQ_LICENSE_PATH']),
        'xtquant':   (True, ['XT_ACCOUNT_ID']),
        'tushare':   (True, ['TUSHARE_TOKEN']),
        'tiger':     (True, ['TIGER_ID', 'TIGER_PRIVATE_KEY']),

        # ---- 需要认证但通过各自SDK配置（不在 settings 中） ----
        'futu':      (True, []),      # 通过 FutuOpenD 本地网关配置
        'ib':        (True, []),      # 通过 IB Gateway/TWS 本地配置
        'oes':       (True, []),      # 通过 OES 配置文件
    }

    # ---- 原生 HTTP 数据源（不经过工厂，直接走 MarketDataGateway） ----
    NATIVE_SOURCES = {'sina', 'sohu', 'tencent'}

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

        logger.debug("数据源工厂初始化完成（懒加载 + 认证感知模式）")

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
            ('myquant', 'src.core.data.myquant_adapter', 'MyQuantDataSource'),
            ('joinquant', 'src.core.data.joinquant_adapter', 'JoinQuantDataSource'),
            ('ricequant', 'src.core.data.ricequant_adapter', 'RiceQuantDataSource'),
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

            self._ensure_adapter_loaded(source_name)

            if source_name not in self._source_classes:
                raise ValueError(f"数据源未注册: {source_name}")

            try:
                # ★ 实例化适配器（此时才触发认证）
                self._sources[source_name] = self._source_classes[source_name]()
                logger.info(f"数据源实例已创建: {source_name}")
            except Exception as e:
                logger.error(f"创建数据源 {source_name} 失败: {e}")
                if source_name != 'builtin':
                    logger.warning(f"回退到内置数据源")
                    return self._get_source('builtin', symbol)
                raise

        return self._sources[source_name]

    def _check_auth_configured(self, name: str) -> bool:
        """
        检查数据源的认证信息是否已配置

        对于无需认证的数据源，始终返回 True。
        对于需要认证的数据源，检查 .env 中是否配置了必需的认证字段。
        """
        auth_info = self._AUTH_REQUIREMENTS.get(name, (True, []))
        needs_auth, required_fields = auth_info

        if not needs_auth:
            return True  # 无需认证，始终可用

        if not required_fields:
            # 通过外部 SDK 配置（futu/ib/oes），
            # 只要模块可导入就认为认证可用（SDK自身管理连接）
            return True

        # 需要认证：检查 settings 中是否配置了必需字段
        from src.config.settings import settings as app_settings
        for field in required_fields:
            value = getattr(app_settings, field, None)
            if not value:
                logger.debug(f"数据源 [{name}] 缺少认证配置: {field}")
                return False
        return True

    def get_all_available_sources(self) -> Dict[str, bool]:
        """
        获取所有数据源的可用性状态（含认证配置检查）

        可用性判断标准：
        1. 无需认证的数据源（builtin/akshare/tickflow）：模块可导入即视为可用
        2. 需要认证的数据源（tqsdk/ctp/myquant等）：
           a. Python 包已安装（模块可导入）
           b. .env 中已配置认证信息
           两者都满足才视为可用
        3. 不存在包名/类名无法导入的情况

        注意：此方法会尝试加载所有适配器模块，但不会实例化它们。
              网络可达性由 MarketDataGateway 健康检查负责。

        Returns:
            {name: is_available}
            其中 available = module_importable AND (no_auth_needed OR auth_configured)
        """
        # ---- 内置数据源始终可用 ----
        result = {'builtin': True}

        # ---- 原生 HTTP 数据源 ----
        for native_src in self.NATIVE_SOURCES:
            # sina/sohu/tencent 是原生 HTTP 实现，不需要工厂
            # 但标记为可用（网络探测由 MarketDataGateway 负责）
            result[native_src] = True

        # ---- 适配器数据源 ----
        for name, module_path, class_name in self._adapter_imports:
            # 步骤1: 检查模块是否可导入
            module_ok = False
            try:
                module = __import__(module_path, fromlist=[class_name])
                getattr(module, class_name)
                module_ok = True
            except ImportError:
                logger.debug(f"数据源 [{name}] 缺少 Python 依赖（{module_path}），"
                           f"请安装对应 SDK")
            except Exception as e:
                logger.debug(f"数据源 [{name}] 模块加载异常: {e}")

            if not module_ok:
                result[name] = False
                continue

            # 步骤2: 检查是否需要认证 + 是否已配置
            auth_ok = self._check_auth_configured(name)
            if not auth_ok:
                logger.debug(f"数据源 [{name}] 缺少认证配置，"
                           f"请在 .env 中配置相应凭据")

            result[name] = auth_ok

        return result

    def get_source_detail(self, name: str) -> Dict[str, Any]:
        """
        获取指定数据源的详细可用性信息

        Returns:
            {
                "name": str,
                "category": "no_auth" | "auth_required" | "native",
                "module_available": bool,
                "auth_configured": bool,
                "is_available": bool,
                "required_fields": [...],
                "missing_fields": [...],
                "note": str
            }
        """
        if name in self.NATIVE_SOURCES:
            return {
                "name": name,
                "category": "native",
                "module_available": True,
                "auth_configured": True,
                "is_available": True,
                "required_fields": [],
                "missing_fields": [],
                "note": "原生 HTTP 实现，无需导入或认证"
            }

        if name == 'builtin':
            return {
                "name": name,
                "category": "no_auth",
                "module_available": True,
                "auth_configured": True,
                "is_available": True,
                "required_fields": [],
                "missing_fields": [],
                "note": "内置数据源，始终可用"
            }

        auth_info = self._AUTH_REQUIREMENTS.get(name, (True, []))
        needs_auth, required_fields = auth_info

        # 检查模块导入
        module_ok = False
        for adapter_name, module_path, class_name in self._adapter_imports:
            if adapter_name == name:
                try:
                    module = __import__(module_path, fromlist=[class_name])
                    getattr(module, class_name)
                    module_ok = True
                except ImportError:
                    pass
                except Exception:
                    pass
                break

        # 检查认证
        auth_ok = self._check_auth_configured(name)

        # 找出缺失的认证字段
        missing_fields = []
        if needs_auth and required_fields:
            from src.config.settings import settings as app_settings
            missing_fields = [
                f for f in required_fields
                if not getattr(app_settings, f, None)
            ]

        category = "no_auth" if not needs_auth else "auth_required"

        note = ""
        if not module_ok:
            note = "缺少 Python 依赖，请安装对应 SDK"
        elif needs_auth and not auth_ok:
            note = f"缺少认证配置: {', '.join(missing_fields)}"
        elif not needs_auth:
            note = "无需认证，开箱即用"
        else:
            note = "认证已配置，可用"

        return {
            "name": name,
            "category": category,
            "module_available": module_ok,
            "auth_configured": auth_ok,
            "is_available": module_ok and auth_ok,
            "required_fields": required_fields,
            "missing_fields": missing_fields,
            "note": note
        }

    def get_all_sources_detail(self) -> List[Dict[str, Any]]:
        """
        获取所有数据源的详细可用性信息

        Returns:
            按类别排序的详细列表
        """
        all_names = {'builtin'} | set(self.NATIVE_SOURCES)
        for name, _, _ in self._adapter_imports:
            all_names.add(name)

        details = [self.get_source_detail(name) for name in sorted(all_names)]

        # 排序：开箱即用 > 原生 > 已配置认证 > 待配置 > 不可用
        sort_order = {
            "no_auth": 0, "native": 1, "auth_configured": 2,
            "auth_required": 3
        }
        details.sort(key=lambda d: (
            sort_order.get(
                "no_auth" if (d["category"] == "no_auth") else
                ("auth_configured" if (d["category"] == "auth_required" and d["is_available"]) else
                 d["category"]),
                0
            ),
            d["name"]
        ))
        return details


# 全局单例
data_source_factory = DataSourceFactory()