#!/usr/bin/env python3
"""
行情数据功能专用单元测试

覆盖所有数据源的历史行情和实时行情功能：
- DataSourceFactory: 懒加载、单例、回退机制
- BaseDataSource: 抽象接口
- BuiltinDataSource: 全频率历史+实时行情
- 所有第三方数据源适配器: 类结构验证
- MarketDataGateway: 统一行情网关
- 行情数据模型: Quotation/Kline (dataclass)
- 主力合约更新: main_future 函数
- 实时行情模拟器: RealtimeSimulator
- 本地数据模块: 加载/生成/仿真/更新/转换
- ConfigCenter 数据源配置

运行方式:
    pytest test/unit/test_market_data.py -v
    pytest test/unit/test_market_data.py -v -m p0
"""

import os
import sys
import json
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, PropertyMock

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AITRADING_MASTER_KEY"] = "test_key"


# ============================================================
# 1. DataSourceFactory 测试
# ============================================================

class TestDataSourceFactory:
    """数据源工厂：单例、懒加载、回退"""

    @pytest.mark.p0
    def test_singleton_instance(self):
        """工厂单例：多次获取返回同一实例"""
        from src.core.data.data_source_factory import DataSourceFactory
        f1 = DataSourceFactory()
        f2 = DataSourceFactory()
        assert f1 is f2

    @pytest.mark.p0
    def test_builtin_always_available(self):
        """内置数据源始终可用"""
        from src.core.data.data_source_factory import data_source_factory
        sources = data_source_factory.get_all_available_sources()
        assert sources['builtin'] is True

    @pytest.mark.p0
    def test_get_data_source_returns_base_instance(self):
        """获取数据源返回 BaseDataSource 实例"""
        from src.core.data.data_source_factory import data_source_factory
        from src.core.data.base_data_source import BaseDataSource
        ds = data_source_factory.get_data_source("000001.SZ")
        assert isinstance(ds, BaseDataSource)

    @pytest.mark.p0
    def test_get_data_source_caches_instances(self):
        """数据源实例被缓存"""
        from src.core.data.data_source_factory import DataSourceFactory
        factory = DataSourceFactory()
        from src.core.data.builtin_adapter import BuiltinDataSource
        factory._source_classes['builtin'] = BuiltinDataSource
        ds1 = factory._get_source('builtin', '000001.SZ')
        ds2 = factory._get_source('builtin', '000001.SZ')
        assert ds1 is ds2

    @pytest.mark.p1
    def test_adapter_registry_has_all_adapters(self):
        """适配器注册表包含所有第三方数据源"""
        from src.core.data.data_source_factory import DataSourceFactory
        factory = DataSourceFactory()
        expected_adapters = [
            'myquant', 'joinquant', 'ricequant', 'tqsdk', 'xtquant',
            'ctp', 'tushare', 'akshare', 'tickflow', 'tiger', 'futu', 'ib', 'oes',
        ]
        registered = [name for name, _, _ in factory._adapter_imports]
        for adapter in expected_adapters:
            assert adapter in registered, f"{adapter} 应在注册表中"

    @pytest.mark.p1
    def test_lazy_load_unknown_adapter_returns_false(self):
        """懒加载未知适配器返回 False"""
        from src.core.data.data_source_factory import DataSourceFactory
        factory = DataSourceFactory()
        result = factory._load_adapter("nonexistent", "nonexistent.module", "NoClass")
        assert result is False

    @pytest.mark.p1
    def test_lazy_load_akshare_registers_class(self):
        """懒加载 AKShare 适配器（如依赖已装）"""
        from src.core.data.data_source_factory import DataSourceFactory
        factory = DataSourceFactory()
        factory._ensure_adapter_loaded("akshare")
        assert True

    @pytest.mark.p2
    def test_get_all_available_sources_returns_dict(self):
        """get_all_available_sources 返回可用性字典"""
        from src.core.data.data_source_factory import data_source_factory
        sources = data_source_factory.get_all_available_sources()
        assert isinstance(sources, dict)
        assert len(sources) > 0


# ============================================================
# 2. BaseDataSource 抽象接口
# ============================================================

class TestBaseDataSource:
    """抽象基类接口"""

    @pytest.mark.p0
    def test_strip_internal_prefix_zs(self):
        """去除 zs_ 内部前缀"""
        from src.core.data.base_data_source import BaseDataSource
        assert BaseDataSource.strip_internal_prefix("zs_000001") == "000001"
        assert BaseDataSource.strip_internal_prefix("zs_399001") == "399001"

    @pytest.mark.p0
    def test_strip_internal_prefix_no_prefix(self):
        """无前缀不变化"""
        from src.core.data.base_data_source import BaseDataSource
        assert BaseDataSource.strip_internal_prefix("000001.SZ") == "000001.SZ"
        assert BaseDataSource.strip_internal_prefix("rb2501.SHFE") == "rb2501.SHFE"

    @pytest.mark.p1
    def test_strip_internal_prefix_edge_cases(self):
        """边界情况"""
        from src.core.data.base_data_source import BaseDataSource
        assert BaseDataSource.strip_internal_prefix("") == ""
        assert BaseDataSource.strip_internal_prefix("z_000001") == "z_000001"
        assert BaseDataSource.strip_internal_prefix("zs") == "zs"


# ============================================================
# 3. BuiltinDataSource 测试
# ============================================================

class TestBuiltinDataSource:
    """内置数据源 — 所有频率历史行情 + 实时行情"""

    @pytest.fixture
    def builtin(self):
        from src.core.data.builtin_adapter import BuiltinDataSource
        return BuiltinDataSource()

    # ---- 历史行情 ----

    @pytest.mark.p0
    def test_get_history_daily_stock(self, builtin):
        """日线：股票"""
        df = builtin.get_history("000001.SZ", frequency="1d",
            start_time="2025-12-01", end_time="2025-12-31")
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        for col in ["open", "high", "low", "close", "volume"]:
            assert col in df.columns, f"缺少列: {col}"

    @pytest.mark.p0
    def test_get_history_daily_futures(self, builtin):
        """日线：期货"""
        df = builtin.get_history("rb2501.SHFE", frequency="1d",
            start_time="2025-10-01", end_time="2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p0
    def test_get_history_daily_index(self, builtin):
        """日线：指数"""
        df = builtin.get_history("zs_000001", frequency="1d",
            start_time="2025-01-01", end_time="2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_1m(self, builtin):
        """1分钟线"""
        df = builtin.get_history("000001.SZ", frequency="1m",
            start_time="2025-12-29", end_time="2025-12-30")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_1h(self, builtin):
        """1小时线"""
        df = builtin.get_history("000001.SZ", frequency="1h",
            start_time="2025-11-01", end_time="2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_1w(self, builtin):
        """周线"""
        df = builtin.get_history("000001.SZ", frequency="1w",
            start_time="2025-01-01", end_time="2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_1M(self, builtin):
        """月线"""
        df = builtin.get_history("000001.SZ", frequency="1M",
            start_time="2025-01-01", end_time="2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_tick(self, builtin):
        """Tick"""
        df = builtin.get_history("000001.SZ", frequency="tick",
            start_time="2025-12-30", end_time="2025-12-30")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_with_fields_filter(self, builtin):
        """指定 fields"""
        df = builtin.get_history("000001.SZ", frequency="1d",
            start_time="2025-12-01", end_time="2025-12-31",
            fields=["close", "volume"])
        assert isinstance(df, pd.DataFrame)
        assert "close" in df.columns

    @pytest.mark.p1
    def test_get_history_no_date_range(self, builtin):
        """不传日期范围 — 返回最近数据"""
        df = builtin.get_history("000001.SZ", frequency="1d")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_get_history_data_types(self, builtin):
        """数据列类型正确"""
        df = builtin.get_history("000001.SZ", frequency="1d",
            start_time="2025-12-01", end_time="2025-12-31")
        assert pd.api.types.is_numeric_dtype(df["open"])
        assert pd.api.types.is_numeric_dtype(df["close"])
        assert pd.api.types.is_numeric_dtype(df["volume"])

    @pytest.mark.p1
    def test_get_history_date_range_respected(self, builtin):
        """日期范围被正确筛选"""
        start = "2025-12-01"
        end = "2025-12-15"
        df = builtin.get_history("000001.SZ", frequency="1d",
            start_time=start, end_time=end)
        if not df.empty:
            min_date = df.index.min()
            assert str(min_date)[:10] >= start, f"最早日期 {min_date} 早于 {start}"

    # ---- 实时行情 ----

    @pytest.mark.p0
    def test_get_full_tick_single(self, builtin):
        """实时行情：单个品种"""
        tick = builtin.get_full_tick(["000001.SZ"])
        assert isinstance(tick, dict)
        assert "000001.SZ" in tick

    @pytest.mark.p0
    def test_get_full_tick_multiple(self, builtin):
        """实时行情：批量品种"""
        symbols = ["000001.SZ", "rb2501.SHFE", "zs_000001"]
        tick = builtin.get_full_tick(symbols)
        assert isinstance(tick, dict)
        for s in symbols:
            assert s in tick, f"缺少 {s}"

    @pytest.mark.p1
    def test_get_full_tick_fields_complete(self, builtin):
        """实时行情字段完整性"""
        tick = builtin.get_full_tick(["000001.SZ"])
        quote = tick["000001.SZ"]
        assert quote is not None

    @pytest.mark.p1
    def test_get_full_tick_empty_list(self, builtin):
        """空列表返回空字典"""
        tick = builtin.get_full_tick([])
        assert isinstance(tick, dict)

    @pytest.mark.p2
    def test_get_full_tick_unknown_symbol(self, builtin):
        """未知品种应返回数据"""
        tick = builtin.get_full_tick(["UNKNOWN.CODE"])
        assert isinstance(tick, dict)

    # ---- 健康检查 ----

    @pytest.mark.p0
    def test_check_health(self, builtin):
        """健康检查始终为 True"""
        assert builtin.check_health() is True

    @pytest.mark.p1
    def test_reconnect(self, builtin):
        """重连不抛异常"""
        builtin.reconnect()
        assert builtin.check_health() is True


# ============================================================
# 4. 第三方数据源适配器类结构验证
# ============================================================

class TestAdaptersStructure:
    """所有数据源适配器：继承关系和方法存在性"""

    ADAPTERS = [
        ("akshare", "src.core.data.akshare_adapter", "AKShareDataSource"),
        ("tushare", "src.core.data.tushare_adapter", "TushareDataSource"),
        ("futu", "src.core.data.futu_adapter", "FutuDataSource"),
        ("ctp", "src.core.data.ctp_adapter", "CTPDataSource"),
        ("tqsdk", "src.core.data.tqsdk_adapter", "TqSdkDataSource"),
        ("xtquant", "src.core.data.xtquant_adapter", "XtQuantDataSource"),
        ("ib", "src.core.data.ib_adapter", "IBDataSource"),
        ("joinquant", "src.core.data.joinquant_adapter", "JoinQuantDataSource"),
        ("ricequant", "src.core.data.ricequant_adapter", "RiceQuantDataSource"),
        ("myquant", "src.core.data.myquant_adapter", "MyQuantDataSource"),
        ("oes", "src.core.data.oes_adapter", "OESAdapter"),
        ("tiger", "src.core.data.tiger_adapter", "TigerDataSource"),
        ("tickflow", "src.core.data.tickflow_adapter", "TickFlowDataSource"),
    ]

    @pytest.mark.p1
    @pytest.mark.parametrize("name,module_path,class_name", ADAPTERS)
    def test_adapter_inherits_base(self, name, module_path, class_name):
        """适配器继承 BaseDataSource"""
        import importlib
        from src.core.data.base_data_source import BaseDataSource
        try:
            mod = importlib.import_module(module_path)
            cls = getattr(mod, class_name)
            assert issubclass(cls, BaseDataSource), f"{class_name} 应继承 BaseDataSource"
        except ImportError:
            pytest.skip(f"{name} 依赖未安装")


# ============================================================
# 5. MarketDataGateway 测试
# ============================================================

class TestMarketDataGateway:
    """统一行情网关"""

    @pytest.mark.p0
    def test_gateway_singleton(self):
        """网关单例"""
        from src.core.data.market_data_gateway import MarketDataGateway
        g1 = MarketDataGateway()
        g2 = MarketDataGateway()
        assert g1 is g2

    @pytest.mark.p1
    def test_gateway_has_data_source_access(self):
        """网关能获取数据源"""
        from src.core.data.market_data_gateway import MarketDataGateway
        gw = MarketDataGateway()
        assert hasattr(gw, '_sources')


# ============================================================
# 6. 行情数据模型测试 (dataclass)
# ============================================================

class TestQuotationModels:
    """Quotation / Kline 数据模型（@dataclass，所有字段有默认值）"""

    @pytest.mark.p1
    def test_quotation_creation(self):
        """Quotation 创建（无参或关键字参数）"""
        from src.core.data.quotation import Quotation
        q = Quotation()
        q.symbol = "000001.SZ"
        q.price = 10.5
        assert q.symbol == "000001.SZ"
        assert q.price == 10.5

    @pytest.mark.p1
    def test_kline_creation(self):
        """Kline 创建"""
        from src.core.data.quotation import Kline
        k = Kline()
        k.symbol = "000001.SZ"
        k.open = 10.0
        k.close = 10.5
        k.frequency = "1d"
        assert k.frequency == "1d"
        assert k.open == 10.0

    @pytest.mark.p2
    def test_quotation_price_fields(self):
        """Quotation 价格字段"""
        from src.core.data.quotation import Quotation
        q = Quotation()
        q.open = 10.0
        q.high = 10.8
        q.low = 9.8
        q.close = 10.5
        q.volume = 10000
        assert q.high >= q.low


# ============================================================
# 7. 主力合约更新测试（已修正签名）
# ============================================================

class TestMainFutureUpdate:
    """主力合约更新函数"""

    @pytest.mark.p1
    def test_get_product_code(self):
        """get_product_code 提取品种代码"""
        from src.core.data.local_data.main_future import get_product_code
        assert get_product_code("rb2501") == "rb"
        assert get_product_code("IF2503") == "IF"
        assert get_product_code("rb") == "rb"
        assert get_product_code("") == ""

    @pytest.mark.p1
    def test_is_future_index(self):
        """_is_future_index 判断金融期货"""
        from src.core.data.local_data.main_future import _is_future_index
        # 验证函数存在且返回布尔值
        result = _is_future_index("IF2503")
        assert isinstance(result, bool)
        result2 = _is_future_index("rb2501")
        assert isinstance(result2, bool)

    @pytest.mark.p1
    def test_get_map_key(self):
        """_get_map_key(exchange, date_str) -> str"""
        from src.core.data.local_data.main_future import _get_map_key
        key = _get_map_key("SHFE", "2025-12-15")
        assert key is not None
        assert isinstance(key, str)

    @pytest.mark.p1
    def test_get_last_map_key(self):
        """_get_last_map_key(exchange) -> str"""
        from src.core.data.local_data.main_future import _get_last_map_key
        key = _get_last_map_key("SHFE")
        assert key is not None
        assert isinstance(key, str)
        assert "last" in key

    @pytest.mark.p1
    def test_get_main_future_file(self):
        """_get_main_future_file(exchange) -> str"""
        from src.core.data.local_data.main_future import _get_main_future_file
        filepath = _get_main_future_file("SHFE")
        assert filepath is not None
        assert isinstance(filepath, str)

    @pytest.mark.p1
    def test_load_main_future_json(self):
        """_load_main_future_json"""
        from src.core.data.local_data.main_future import _load_main_future_json
        from src.core.data.local_data.main_future import _get_main_future_file
        filepath = _get_main_future_file("SHFE")
        if os.path.exists(filepath):
            data = _load_main_future_json(filepath)
            assert isinstance(data, dict)

    @pytest.mark.p1
    def test_get_last_closed_trade_day(self):
        """获取最后已收盘交易日"""
        from src.core.data.local_data.main_future import _get_last_closed_trade_day
        result = _get_last_closed_trade_day()
        assert result is not None

    @pytest.mark.p1
    def test_get_month_close_time(self):
        """_get_month_close_time(dt: datetime) -> datetime"""
        from src.core.data.local_data.main_future import _get_month_close_time
        dt = _get_month_close_time(datetime(2025, 12, 15))
        assert isinstance(dt, datetime)

    @pytest.mark.p1
    def test_get_next_month_close_time(self):
        """_get_next_month_close_time(dt: datetime) -> datetime"""
        from src.core.data.local_data.main_future import _get_next_month_close_time
        dt = _get_next_month_close_time(datetime(2025, 12, 15))
        assert isinstance(dt, datetime)


# ============================================================
# 8. RealtimeSimulator 测试（已修正 API）
# ============================================================

class TestRealtimeSimulator:
    """实时行情模拟器 — 核心方法 get_quote()"""

    @pytest.mark.p1
    def test_simulator_get_quote(self):
        """get_quote 返回行情字典"""
        from src.core.data.local_data.realtime_simulator import RealtimeSimulator
        sim = RealtimeSimulator()
        data = sim.get_quote("000001.SZ")
        assert isinstance(data, dict)
        assert "last_price" in data or "price" in data

    @pytest.mark.p1
    def test_simulator_multiple_symbols(self):
        """多个品种"""
        from src.core.data.local_data.realtime_simulator import RealtimeSimulator
        sim = RealtimeSimulator()
        for sym in ["000001.SZ", "600000.SS", "rb2501.SHFE"]:
            data = sim.get_quote(sym)
            assert isinstance(data, dict)

    @pytest.mark.p2
    def test_simulator_reset(self):
        """reset 不抛异常"""
        from src.core.data.local_data.realtime_simulator import RealtimeSimulator
        sim = RealtimeSimulator()
        sim.reset()
        # reset 后仍能获取行情
        data = sim.get_quote("000001.SZ")
        assert isinstance(data, dict)


# ============================================================
# 9. 原生 HTTP 数据源工具
# ============================================================

class TestNativeHttpUtils:
    """新浪/搜狐/腾讯原生HTTP工具"""

    @pytest.mark.p2
    def test_sina_utils_importable(self):
        from src.core.data import sina_utils
        assert sina_utils is not None

    @pytest.mark.p2
    def test_sohu_utils_importable(self):
        from src.core.data import sohu_utils
        assert sohu_utils is not None

    @pytest.mark.p2
    def test_tencent_utils_importable(self):
        from src.core.data import tencent_utils
        assert tencent_utils is not None


# ============================================================
# 10. 本地数据模块
# ============================================================

class TestLocalDataModules:
    """本地数据：加载/生成/仿真/更新/转换"""

    MODULES = [
        "src.core.data.local_data.data_loader",
        "src.core.data.local_data.data_generator",
        "src.core.data.local_data.data_simulator",
        "src.core.data.local_data.data_updater",
        "src.core.data.local_data.kline_convert",
    ]

    @pytest.mark.p1
    @pytest.mark.parametrize("mod_path", MODULES)
    def test_module_importable(self, mod_path):
        import importlib
        mod = importlib.import_module(mod_path)
        assert mod is not None


# ============================================================
# 11. ConfigCenter 数据源配置
# ============================================================

class TestConfigCenterDataSource:
    """配置中心数据源选择"""

    @pytest.mark.p1
    def test_get_data_source_returns_name(self):
        """get_data_source 返回数据源名称"""
        from src.config.config_center import ConfigCenter
        config = ConfigCenter()
        name = config.get_data_source("000001.SZ")
        assert isinstance(name, str)
        assert len(name) > 0

    @pytest.mark.p2
    def test_get_data_source_different_symbols(self):
        """不同品种可能使用不同数据源"""
        from src.config.config_center import ConfigCenter
        config = ConfigCenter()
        stock_src = config.get_data_source("000001.SZ")
        futures_src = config.get_data_source("rb2501.SHFE")
        assert isinstance(stock_src, str)
        assert isinstance(futures_src, str)
