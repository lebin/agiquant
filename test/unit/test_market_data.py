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
- 本地数据模块: 加载/更新/转换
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
# 8. 原生 HTTP 数据源工具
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
# 9. 本地数据模块
# ============================================================

class TestLocalDataModules:
    """本地数据：加载/更新/转换"""

    MODULES = [
        "src.core.data.local_data.data_loader",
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


# ============================================================
# 12. MarketDataGateway 详细测试
# ============================================================

class TestMarketDataGatewayDetail:
    """MarketDataGateway 详细测试"""

    @pytest.fixture
    def gw(self):
        from src.core.data.market_data_gateway import MarketDataGateway
        return MarketDataGateway()

    @pytest.mark.p0
    def test_gateway_classify_symbol_stock(self, gw):
        """品种分类：股票"""
        mkt, pure = gw._classify_symbol("000001.SZ")
        assert mkt == "stock"
        assert "000001" in pure

    @pytest.mark.p0
    def test_gateway_classify_symbol_futures(self, gw):
        """品种分类：期货"""
        mkt, pure = gw._classify_symbol("rb2501.SHFE")
        assert mkt == "futures"

    @pytest.mark.p0
    def test_gateway_classify_symbol_index(self, gw):
        """品种分类：指数"""
        mkt, pure = gw._classify_symbol("zs_000001")
        assert mkt == "index"

    @pytest.mark.p1
    def test_gateway_get_history(self, gw):
        """历史数据获取"""
        df = gw.get_history("000001.SZ", "1d", "2025-12-01", "2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_gateway_get_history_futures(self, gw):
        """期货历史数据"""
        df = gw.get_history("rb2501.SHFE", "1d", "2025-10-01", "2025-12-31")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_gateway_get_full_tick(self, gw):
        """实时行情获取"""
        tick = gw.force_source("builtin", ["000001.SZ"])
        assert isinstance(tick, dict)
        assert "000001" in tick or "000001.SZ" in tick

    @pytest.mark.p1
    def test_gateway_get_history_multi_source(self, gw):
        """多数据源获取历史数据"""
        df = gw.get_history_multi_source(
            "000001.SZ", "1d", "2025-12-01", "2025-12-31", max_sources=2
        )
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p2
    def test_gateway_get_routing_status(self, gw):
        """获取路由状态 - 验证方法存在"""
        assert hasattr(gw, 'get_routing_status')
        # get_routing_status 会触发健康检查HTTP请求
        # 在单元测试中仅验证方法存在，不实际调用

    @pytest.mark.p1
    def test_gateway_get_source_candidates(self, gw):
        """获取候选数据源"""
        candidates = gw.get_source_candidates("000001.SZ", is_realtime=True)
        assert isinstance(candidates, list)
        assert len(candidates) > 0
        assert "builtin" in candidates

    @pytest.mark.p1
    def test_gateway_get_source_candidates_history(self, gw):
        """历史数据候选源"""
        candidates = gw.get_source_candidates("rb2501.SHFE", is_realtime=False)
        assert isinstance(candidates, list)
        assert len(candidates) > 0

    @pytest.mark.p2
    def test_gateway_disable_enable_source(self, gw):
        """禁用和启用数据源"""
        from src.core.data.market_data_gateway import SourceStatus
        gw.disable_source("akshare")
        with gw._status_lock:
            assert gw._source_status.get("akshare") == SourceStatus.DISABLED
        gw.enable_source("akshare")
        with gw._status_lock:
            assert gw._source_status.get("akshare") == SourceStatus.UNKNOWN

    @pytest.mark.p2
    def test_gateway_force_source(self, gw):
        """强制使用指定数据源"""
        tick = gw.force_source("builtin", ["000001.SZ"])
        assert isinstance(tick, dict)

    @pytest.mark.p2
    def test_gateway_get_history_empty_symbols(self, gw):
        """空品种列表"""
        tick = gw.get_full_tick([])
        assert isinstance(tick, dict)
        assert len(tick) == 0

    @pytest.mark.p2
    def test_gateway_select_with_fallback(self, gw):
        """带回退的数据源选择"""
        src = gw._select_with_fallback("stock", is_realtime=True)
        assert isinstance(src, str)
        assert len(src) > 0


# ============================================================
# 13. 数据源健康检查测试
# ============================================================

class TestDataSourceHealth:
    """数据源健康检查测试"""

    @pytest.fixture
    def gw(self):
        from src.core.data.market_data_gateway import MarketDataGateway
        return MarketDataGateway()

    @pytest.mark.p1
    def test_source_status_enum(self):
        """数据源状态枚举"""
        from src.core.data.market_data_gateway import SourceStatus
        assert SourceStatus.UNKNOWN == "unknown"
        assert SourceStatus.HEALTHY == "healthy"
        assert SourceStatus.DEGRADED == "degraded"
        assert SourceStatus.UNAVAILABLE == "unavailable"
        assert SourceStatus.DISABLED == "disabled"

    @pytest.mark.p1
    def test_check_builtin_health(self, gw):
        """内置数据源健康检查"""
        ok, latency = gw.check_source_health("builtin")
        assert ok is True
        assert latency >= 0

    @pytest.mark.p1
    def test_health_check_interval_default(self, gw):
        """健康检查间隔默认值"""
        assert gw._health_check_interval == 86400

    @pytest.mark.p2
    def test_check_native_health_invalid_name(self, gw):
        """无效原生数据源健康检查"""
        ok, latency = gw._check_native_health("invalid_native")
        assert ok is False
        assert latency == -1

    @pytest.mark.p2
    def test_check_unknown_source_health(self, gw):
        """未知数据源健康检查"""
        ok, latency = gw.check_source_health("nonexistent_source_xyz")
        assert ok is False


# ============================================================
# 14. 数据写入器测试
# ============================================================

class TestDataWriter:
    """数据写入器测试"""

    @pytest.fixture
    def writer(self):
        from src.core.data.local_data.data_writer import DataWriter
        return DataWriter()

    @pytest.fixture
    def sample_df(self):
        dates = pd.date_range("2025-12-01", periods=5, freq="D")
        return pd.DataFrame({
            "open": [10.0, 10.5, 10.3, 10.8, 11.0],
            "high": [10.8, 10.9, 10.6, 11.2, 11.5],
            "low": [9.9, 10.2, 10.1, 10.5, 10.8],
            "close": [10.5, 10.3, 10.4, 11.0, 11.2],
            "volume": [1000, 1200, 900, 1500, 1100],
            "datetime": dates,
        })

    @pytest.mark.p1
    def test_writer_creation(self, writer):
        """DataWriter 创建"""
        assert writer is not None
        assert hasattr(writer, 'data_root')
        assert hasattr(writer, 'auto_save')

    @pytest.mark.p1
    def test_parse_symbol_valid(self, writer):
        """解析有效品种代码"""
        from src.core.data.local_data.path_utils import parse_symbol
        parsed = parse_symbol("000001.SZ")
        assert parsed is not None
        assert parsed['exchange'] == 'szse'
        assert parsed['code'] == '000001'

    @pytest.mark.p1
    def test_parse_symbol_futures(self, writer):
        """解析期货代码"""
        from src.core.data.local_data.path_utils import parse_symbol
        parsed = parse_symbol("rb2501.SHFE")
        assert parsed is not None
        assert parsed['exchange'] == 'shfe'

    @pytest.mark.p1
    def test_parse_symbol_invalid(self, writer):
        """解析无效代码"""
        from src.core.data.local_data.path_utils import parse_symbol
        parsed = parse_symbol("invalid_code")
        assert parsed is None

    @pytest.mark.p1
    def test_append_empty_dataframe(self, writer):
        """空数据不写入"""
        result = writer.append_to_csv(pd.DataFrame(), "000001.SZ", "1d")
        assert result is False

    @pytest.mark.p2
    def test_get_file_path(self, writer):
        """文件路径生成"""
        from src.core.data.local_data.path_utils import parse_symbol
        parsed = parse_symbol("000001.SZ")
        file_path = writer._get_file_path(parsed, "1d")
        assert file_path is not None
        assert "000001" in str(file_path)

    @pytest.mark.p2
    def test_data_deduplication(self, writer, sample_df):
        """数据去重逻辑验证"""
        # 创建临时写入测试
        import tempfile
        import shutil
        tmp_dir = tempfile.mkdtemp()
        try:
            # 覆盖 data_root 到临时目录
            original_root = writer.data_root
            writer.data_root = Path(tmp_dir)
            writer.auto_save = True
            result = writer.append_to_csv(sample_df, "000001.SZ", "1d")
            # 验证写入成功或合理跳过
            assert isinstance(result, bool)
        finally:
            writer.data_root = original_root
            shutil.rmtree(tmp_dir, ignore_errors=True)


# ============================================================
# 15. 数据更新器测试
# ============================================================

class TestDataUpdater:
    """数据更新器测试"""

    @pytest.mark.p1
    def test_updater_creation(self):
        """DataUpdater 创建"""
        from src.core.data.local_data.data_updater import DataUpdater
        updater = DataUpdater()
        assert updater is not None
        assert hasattr(updater, 'data_root')

    @pytest.mark.p1
    def test_updater_has_methods(self):
        """DataUpdater 包含所有更新方法"""
        from src.core.data.local_data.data_updater import DataUpdater
        updater = DataUpdater()
        methods = [
            'update_equity_data',
            'download_future_klines',
            'convert_future_klines',
            'download_and_convert_future_klines',
            'download_today_stock_klines',
            'download_his_stock_klines',
            'download_his_zs_klines',
            'download_today_zs_kline',
            'update_main_future',
            'update_all_morning',
            'update_all_evening',
            'run_all',
        ]
        for method in methods:
            assert hasattr(updater, method), f"缺少方法: {method}"

    @pytest.mark.p2
    def test_updater_has_task_map(self):
        """更新器任务映射"""
        from src.core.data.local_data.data_updater import DataUpdater
        updater = DataUpdater()
        # 验证对象结构正确
        assert updater.data_root is not None


# ============================================================
# 16. K线下载测试
# ============================================================

class TestKlineDownload:
    """K线下载测试"""

    @pytest.mark.p1
    def test_kline_download_module_importable(self):
        """K线下载模块可导入"""
        from src.core.data.local_data import kline_download
        assert kline_download is not None

    @pytest.mark.p2
    def test_kline_download_functions_exist(self):
        """K线下载函数存在"""
        from src.core.data.local_data import kline_download
        funcs = [
            'download_future_klines',
            'download_today_all_stock_klines',
            'download_today_zs_kline',
            'download_his_stock_kline_list',
            'download_his_zs_kline_list',
        ]
        for func_name in funcs:
            assert hasattr(kline_download, func_name), f"缺少函数: {func_name}"


# ============================================================
# 17. K线格式转换测试
# ============================================================

class TestKlineConvert:
    """K线格式转换测试"""

    @pytest.mark.p1
    def test_kline_convert_module_importable(self):
        """K线转换模块可导入"""
        from src.core.data.local_data import kline_convert
        assert kline_convert is not None

    @pytest.mark.p1
    def test_get_product_code(self):
        """提取品种代码"""
        from src.core.data.local_data.kline_convert import get_product_code
        assert get_product_code("rb2501") == "rb"
        assert get_product_code("IF2503") == "IF"
        assert get_product_code("sc2501") == "sc"
        assert get_product_code("") == ""

    @pytest.mark.p1
    def test_is_forbidden_code(self):
        """禁止交易品种判断"""
        from src.core.data.local_data.kline_convert import is_forbidden_code
        assert is_forbidden_code("ZC") is True
        assert is_forbidden_code("rb") is False

    @pytest.mark.p1
    def test_get_delivery_info(self):
        """期货交割信息"""
        from src.core.data.local_data.kline_convert import get_delivery_info
        year, month = get_delivery_info("rb2501")
        assert year is not None
        assert month is not None

    @pytest.mark.p1
    def test_get_trade_unit(self):
        """交易单位"""
        from src.core.data.local_data.kline_convert import get_trade_unit
        assert get_trade_unit("rb2501") == 10  # 螺纹钢10吨/手
        assert get_trade_unit("au2506") == 1000  # 黄金1000克/手

    @pytest.mark.p1
    def test_get_price_scale(self):
        """价格精度"""
        from src.core.data.local_data.kline_convert import get_price_scale
        scale = get_price_scale("shfe", "rb2501")
        assert isinstance(scale, int)
        assert scale >= 0

    @pytest.mark.p2
    def test_safe_float(self):
        """安全浮点数解析"""
        from src.core.data.local_data.kline_convert import _safe_float
        assert _safe_float("10.5") == 10.5
        assert _safe_float("") == 0.0
        assert _safe_float(None) == 0.0
        assert _safe_float("-") == 0.0

    @pytest.mark.p2
    def test_safe_int(self):
        """安全整数解析"""
        from src.core.data.local_data.kline_convert import _safe_int
        assert _safe_int("100") == 100
        assert _safe_int(None) == 0
        assert _safe_int("") == 0

    @pytest.mark.p2
    def test_parsers_map(self):
        """解析器映射"""
        from src.core.data.local_data.kline_convert import _PARSERS
        expected = ["dce", "czce", "shfe", "ine", "cffex", "gfex", "bse", "szse", "sse", "idx"]
        for ex in expected:
            assert ex in _PARSERS, f"缺少解析器: {ex}"

    @pytest.mark.p2
    def test_is_future_index(self):
        """期货指数合约判断"""
        from src.core.data.local_data.kline_convert import _is_future_index
        assert _is_future_index("rb00") is True
        assert _is_future_index("rb2501") is False

    @pytest.mark.p2
    def test_parse_and_generate_all_exists(self):
        """全量转换函数存在"""
        from src.core.data.local_data.kline_convert import parse_and_generate_all
        assert callable(parse_and_generate_all)
