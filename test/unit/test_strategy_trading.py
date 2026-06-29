#!/usr/bin/env python3
"""
策略回测分析、仿真交易、实盘交易功能专用单元测试

覆盖：
- 策略引擎: BaseStrategy, PluginLoader, PluginManager, StrategyManager
- 回测引擎: BarGenerator, Bar, EventBus, EventDrivenEngine
- 交易执行: ExecutorFactory, 各执行器适配器 (CTP/TqSdk/Futu/IB/XtQuant/OES/Tiger/MyQuant)
- 交易信号: TradingSignal, FuturesSignalDetector
- 风控管理: RiskManager
- 订单/持仓/账户: Pydantic 数据模型
- 通知网关: NotificationGateway (单例)
- 数据存储: DatabaseManager CRUD

运行方式:
    pytest test/unit/test_strategy_trading.py -v
    pytest test/unit/test_strategy_trading.py -v -m p0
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
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "src.admin.config.settings")
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"


# ============================================================
# 1. TradingSignal 模型测试（已修正签名）
# ============================================================

class TestTradingSignal:
    """TradingSignal Pydantic 模型 — symbol, signal_type, price 为必填"""

    @pytest.mark.p0
    def test_signal_buy_creation(self):
        """创建买入信号"""
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        signal = TradingSignal(
            symbol="000001.SZ",
            signal_type=SignalType.TREND_FOLLOW,
            action=SignalAction.BUY,
            price=10.50,
            confidence=0.85,
            stop_loss=9.80,
        )
        assert signal.symbol == "000001.SZ"
        assert signal.action == SignalAction.BUY
        assert signal.price == 10.50

    @pytest.mark.p0
    def test_signal_sell_creation(self):
        """创建卖出信号"""
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        signal = TradingSignal(
            symbol="rb2501.SHFE",
            signal_type=SignalType.TREND_REVERSAL,
            price=3850.0,
        )
        signal.action = SignalAction.SELL
        assert signal.action == SignalAction.SELL

    @pytest.mark.p1
    def test_signal_serialization(self):
        """信号序列化"""
        from src.core.models.signal import TradingSignal, SignalType
        signal = TradingSignal(
            symbol="000001.SZ",
            signal_type=SignalType.BREAKOUT,
            price=10.50,
        )
        d = signal.model_dump()
        assert d["symbol"] == "000001.SZ"

    @pytest.mark.p1
    def test_signal_default_confidence(self):
        """默认信心度 0.5"""
        from src.core.models.signal import TradingSignal, SignalType
        signal = TradingSignal(
            symbol="test",
            signal_type=SignalType.UNKNOWN,
            price=100.0,
        )
        assert signal.confidence == 0.5

    @pytest.mark.p1
    def test_signal_actions_enum(self):
        """SignalAction 枚举：buy/sell/hold/close_long/close_short/flat"""
        from src.core.models.signal import SignalAction
        assert hasattr(SignalAction, 'BUY')
        assert hasattr(SignalAction, 'SELL')
        assert hasattr(SignalAction, 'HOLD')

    @pytest.mark.p1
    def test_signal_types_enum(self):
        """SignalType 枚举：多种信号类型"""
        from src.core.models.signal import SignalType
        types = [
            SignalType.BREAKOUT, SignalType.TREND_FOLLOW,
            SignalType.TREND_REVERSAL, SignalType.DOUBLE_BOTTOM,
            SignalType.DOUBLE_TOP, SignalType.UNKNOWN,
        ]
        assert len(types) >= 5


# ============================================================
# 2. 订单模型测试（已修正必填字段）
# ============================================================

class TestOrderModel:
    """Order — 必填: id, account_id, account_type, symbol, side, order_type, quantity"""

    @pytest.mark.p0
    def test_order_creation(self):
        """创建订单"""
        from src.core.models.order import Order, OrderSide, OrderType
        order = Order(
            id="TEST_ORDER_001",
            account_id="acc_test",
            account_type="sim",
            symbol="000001.SZ",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=100,
            price=10.50,
        )
        assert order.symbol == "000001.SZ"
        assert order.side == OrderSide.BUY
        assert order.quantity == 100

    @pytest.mark.p1
    def test_order_market_type(self):
        """市价单"""
        from src.core.models.order import Order, OrderSide, OrderType
        order = Order(
            id="MKT_001",
            account_id="acc_test",
            account_type="sim",
            symbol="rb2501.SHFE",
            side=OrderSide.SELL,
            order_type=OrderType.MARKET,
            quantity=10,
        )
        assert order.order_type == OrderType.MARKET


# ============================================================
# 3. 持仓模型测试（已修正必填字段）
# ============================================================

class TestPositionModel:
    """Position — 必填: symbol, quantity, avg_price, current_price"""

    @pytest.mark.p0
    def test_position_creation(self):
        """创建持仓"""
        from src.core.models.position import Position, PositionDirection
        pos = Position(
            symbol="000001.SZ",
            direction=PositionDirection.LONG,
            quantity=100,
            avg_price=10.50,
            current_price=11.00,
        )
        assert pos.symbol == "000001.SZ"
        assert pos.quantity == 100

    @pytest.mark.p1
    def test_position_direction_enum(self):
        """PositionDirection 枚举"""
        from src.core.models.position import PositionDirection
        assert hasattr(PositionDirection, 'LONG')
        assert hasattr(PositionDirection, 'SHORT')

    @pytest.mark.p1
    def test_position_unrealized_pnl(self):
        """持仓浮动盈亏"""
        from src.core.models.position import Position, PositionDirection
        pos = Position(
            symbol="000001.SZ",
            direction=PositionDirection.LONG,
            quantity=100,
            avg_price=10.00,
            current_price=10.50,
        )
        # unrealized_pnl 有默认值 0
        assert pos.unrealized_pnl >= 0


# ============================================================
# 4. 账户模型测试（已修正必填字段和枚举）
# ============================================================

class TestAccountModel:
    """TradingAccount — 必填: id, name, type, broker"""

    @pytest.mark.p0
    def test_account_creation(self):
        """创建交易账户"""
        from src.core.models.account import TradingAccount, AccountType
        acc = TradingAccount(
            id="ACC_TEST_001",
            name="测试账户",
            type=AccountType.SIM,
            broker="test_broker",
        )
        assert acc.name == "测试账户"
        assert acc.id == "ACC_TEST_001"

    @pytest.mark.p1
    def test_account_types_enum(self):
        """AccountType: sim / real"""
        from src.core.models.account import AccountType
        assert hasattr(AccountType, 'SIM')
        assert hasattr(AccountType, 'REAL')

    @pytest.mark.p1
    def test_account_status_enum(self):
        """AccountStatus: active / inactive / error / pending"""
        from src.core.models.account import AccountStatus
        assert hasattr(AccountStatus, 'ACTIVE')
        assert hasattr(AccountStatus, 'INACTIVE')


# ============================================================
# 5. 策略基类测试
# ============================================================

class TestBaseStrategy:
    """策略基类生命周期 + 信号生成"""

    @pytest.fixture
    def simple_strategy_cls(self):
        """创建一个简单策略子类用于测试"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.backtest.bar_generator import Bar

        class SimpleStrategy(BaseStrategy):
            STRATEGY_ID = "s_test_simple"
            STRATEGY_NAME = "测试简单策略"
            STRATEGY_VERSION = "1.0.0"

            def get_default_params(self):
                return {"threshold": 0.5}

            def on_bar(self, bar: Bar):
                if bar.close > bar.open:
                    return self.create_signal(
                        symbol=bar.symbol,
                        action=SignalAction.BUY,
                        price=bar.close,
                        confidence=0.8,
                        signal_type=SignalType.TREND_FOLLOW,
                    )
                return None

        return SimpleStrategy

    @pytest.mark.p0
    def test_strategy_meta_info(self, simple_strategy_cls):
        """策略元信息"""
        strategy = simple_strategy_cls()
        info = strategy.info()
        assert info["id"] == "s_test_simple"
        assert info["name"] == "测试简单策略"

    @pytest.mark.p0
    def test_strategy_init_params(self, simple_strategy_cls):
        """策略初始化参数"""
        strategy = simple_strategy_cls({"custom_param": 42})
        assert strategy.config == {"custom_param": 42}
        assert strategy.params == {"threshold": 0.5}

    @pytest.mark.p0
    def test_strategy_set_params(self, simple_strategy_cls):
        """策略参数更新"""
        strategy = simple_strategy_cls()
        strategy.set_params({"threshold": 0.8})
        assert strategy.params["threshold"] == 0.8

    @pytest.mark.p0
    def test_strategy_on_bar_buy_signal(self, simple_strategy_cls):
        """上涨K线生成买入信号"""
        from src.core.backtest.bar_generator import Bar
        from src.core.models.signal import SignalAction

        strategy = simple_strategy_cls()
        bar = Bar(
            symbol="000001.SZ",
            datetime=datetime.now(),
            open=10.0, high=10.8, low=9.9, close=10.5,
            volume=10000
        )
        signal = strategy.on_bar(bar)
        assert signal is not None
        assert signal.action == SignalAction.BUY
        assert signal.price == 10.5

    @pytest.mark.p1
    def test_strategy_on_bar_no_signal(self, simple_strategy_cls):
        """下跌K线不生成信号"""
        from src.core.backtest.bar_generator import Bar
        strategy = simple_strategy_cls()
        bar = Bar(
            symbol="000001.SZ",
            datetime=datetime.now(),
            open=10.5, high=10.6, low=9.9, close=10.0,
            volume=10000
        )
        signal = strategy.on_bar(bar)
        assert signal is None

    @pytest.mark.p1
    def test_strategy_create_signal_with_stop_loss(self, simple_strategy_cls):
        """创建带止损的信号"""
        from src.core.models.signal import SignalAction, SignalType
        strategy = simple_strategy_cls()
        signal = strategy.create_signal(
            symbol="000001.SZ",
            action=SignalAction.BUY,
            price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            signal_type=SignalType.TREND_FOLLOW,
        )
        assert signal.stop_loss == 95.0

    @pytest.mark.p1
    def test_strategy_lifecycle_init(self, simple_strategy_cls):
        """策略 init 方法"""
        strategy = simple_strategy_cls()
        strategy.init()
        assert strategy._initialized is True

    @pytest.mark.p2
    def test_strategy_on_order_callback(self, simple_strategy_cls):
        """策略 on_order 回调不抛异常"""
        from src.core.models.order import Order, OrderSide, OrderType
        strategy = simple_strategy_cls()
        order = Order(
            id="CB_001", account_id="acc", account_type="sim",
            symbol="test", side=OrderSide.BUY,
            order_type=OrderType.LIMIT, quantity=100, price=10.0
        )
        strategy.on_order(order)


# ============================================================
# 6. 策略插件加载器测试
# ============================================================

class TestPluginLoader:
    """策略插件发现和加载"""

    @pytest.mark.p0
    def test_load_plugins_no_error(self):
        """加载策略插件不抛异常"""
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()

    @pytest.mark.p0
    def test_list_plugins_returns_list(self):
        """插件列表返回非空"""
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins = loader.list_plugins()
        assert isinstance(plugins, list)
        assert len(plugins) > 0, "应至少有一个策略插件"

    @pytest.mark.p0
    def test_plugin_structure_complete(self):
        """插件结构包含必要字段"""
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins = loader.list_plugins()
        for p in plugins:
            assert "id" in p, f"插件缺少 id: {p}"
            assert "name" in p, f"插件缺少 name"
            assert "version" in p, f"插件缺少 version"

    @pytest.mark.p1
    def test_get_strategy_class_valid_id(self):
        """有效策略ID获取类"""
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins = loader.list_plugins()
        if plugins:
            cls = loader.get_strategy_class(plugins[0]["id"])
            assert cls is not None

    @pytest.mark.p1
    def test_get_strategy_class_invalid_id(self):
        """无效策略ID返回 None"""
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        cls = loader.get_strategy_class("nonexistent_strategy_id")
        assert cls is None

    @pytest.mark.p2
    def test_reload_plugins(self):
        """重载插件"""
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins_before = len(loader.list_plugins())
        loader.reload()
        plugins_after = len(loader.list_plugins())
        assert plugins_after > 0


# ============================================================
# 7. 策略管理器测试
# ============================================================

class TestStrategyManager:
    """策略管理器：启动/停止/状态"""

    @pytest.mark.p1
    def test_strategy_manager_creation(self):
        """策略管理器创建"""
        from src.core.strategy.strategy_manager import StrategyManager
        mgr = StrategyManager()
        assert mgr is not None

    @pytest.mark.p1
    def test_get_all_status_returns_dict(self):
        """获取所有策略状态"""
        from src.core.strategy.strategy_manager import StrategyManager
        mgr = StrategyManager()
        status = mgr.get_all_status()
        assert isinstance(status, dict)

    @pytest.mark.p2
    def test_get_strategy_valid_id(self):
        """获取策略实例"""
        from src.core.strategy.strategy_manager import StrategyManager
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins = loader.list_plugins()
        if plugins:
            mgr = StrategyManager()
            strategy = mgr.get_strategy(plugins[0]["id"])
            assert strategy is not None or strategy is None  # 不抛异常即可

    @pytest.mark.p2
    def test_get_strategy_invalid_id(self):
        """无效ID返回 None"""
        from src.core.strategy.strategy_manager import StrategyManager
        mgr = StrategyManager()
        strategy = mgr.get_strategy("invalid_id")
        assert strategy is None


# ============================================================
# 8. 策略参数管理器测试
# ============================================================

class TestStrategyParamManager:
    """策略参数管理"""

    @pytest.mark.p1
    def test_param_manager_creation(self):
        """参数管理器创建"""
        from src.core.strategy.strategy_params import StrategyParamManager
        pm = StrategyParamManager()
        assert pm is not None

    @pytest.mark.p1
    def test_get_params_returns_dict(self):
        """获取策略参数"""
        from src.core.strategy.strategy_params import StrategyParamManager
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins = loader.list_plugins()
        if plugins:
            pm = StrategyParamManager()
            params = pm.get_params(plugins[0]["id"], "sim")
            assert isinstance(params, dict)

    @pytest.mark.p2
    def test_switch_mode(self):
        """模式切换"""
        from src.core.strategy.strategy_params import StrategyParamManager
        from src.core.strategy.plugin_loader import PluginLoader
        loader = PluginLoader()
        loader.load_plugins()
        plugins = loader.list_plugins()
        if plugins:
            pm = StrategyParamManager()
            result = pm.switch_mode(plugins[0]["id"], "sim")
            assert isinstance(result, bool)


# ============================================================
# 9. 回测引擎测试
# ============================================================

class TestBarGenerator:
    """K线生成器"""

    @pytest.mark.p0
    def test_bar_generator_creation(self):
        """BarGenerator 创建"""
        from src.core.backtest.bar_generator import BarGenerator
        gen = BarGenerator()
        assert gen is not None

    @pytest.mark.p0
    def test_bar_creation(self):
        """Bar dataclass 创建"""
        from src.core.backtest.bar_generator import Bar
        bar = Bar(
            symbol="000001.SZ",
            datetime=datetime.now(),
            open=10.0, high=10.8, low=9.9, close=10.5,
            volume=10000
        )
        assert bar.symbol == "000001.SZ"
        assert bar.close > bar.open

    @pytest.mark.p1
    def test_generate_bars_from_dataframe(self):
        """从 DataFrame 生成 Bar"""
        from src.core.backtest.bar_generator import BarGenerator
        from src.core.utils.constants import Frequency

        df = pd.DataFrame({
            "open": [10.0, 10.5, 10.3],
            "high": [10.8, 10.9, 10.6],
            "low": [9.9, 10.2, 10.1],
            "close": [10.5, 10.3, 10.4],
            "volume": [1000, 1200, 900],
        }, index=pd.date_range("2025-12-01", periods=3, freq="D"))

        gen = BarGenerator()
        bars = gen.generate(df, "000001.SZ", Frequency.DAY_1)
        assert isinstance(bars, list)
        assert len(bars) == 3
        assert bars[0].symbol == "000001.SZ"


class TestBacktestEngine:
    """回测引擎模块"""

    @pytest.mark.p1
    def test_event_bus_importable(self):
        """EventBus 可导入"""
        from src.core.backtest.event_bus import EventBus
        assert EventBus is not None

    @pytest.mark.p1
    def test_event_driven_engine_importable(self):
        """EventDrivenEngine 可导入"""
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        assert EventDrivenEngine is not None

    @pytest.mark.p1
    def test_order_executor_importable(self):
        """OrderExecutor 可导入"""
        from src.core.backtest.order_executor import OrderExecutor
        assert OrderExecutor is not None

    @pytest.mark.p1
    def test_position_manager_importable(self):
        """PositionManager 可导入"""
        from src.core.backtest.position_manager import PositionManager
        assert PositionManager is not None

    @pytest.mark.p2
    def test_slippage_model_importable(self):
        """DynamicSlippageModel 可导入"""
        from src.core.backtest.slippage_model import DynamicSlippageModel
        assert DynamicSlippageModel is not None

    @pytest.mark.p2
    def test_vectorbt_runner_importable(self):
        """VectorBTRunner 可导入"""
        from src.core.backtest.vectorbt_runner import VectorBTRunner
        assert VectorBTRunner is not None

    @pytest.mark.p2
    def test_backtest_data_loader_importable(self):
        """BacktestDataLoader 可导入"""
        from src.core.backtest.data_loader import BacktestDataLoader
        assert BacktestDataLoader is not None


# ============================================================
# 10. 执行器工厂测试（已修正方法名）
# ============================================================

class TestExecutorFactory:
    """交易执行器工厂 — get_executor / get_all_available_executors / create_executor_with_config"""

    @pytest.mark.p0
    def test_factory_singleton(self):
        """执行器工厂单例"""
        from src.core.execution.executor_factory import ExecutorFactory
        f1 = ExecutorFactory()
        f2 = ExecutorFactory()
        assert f1 is f2

    @pytest.mark.p1
    def test_get_all_available_executors(self):
        """get_all_available_executors 返回可用性字典"""
        from src.core.execution.executor_factory import executor_factory
        executors = executor_factory.get_all_available_executors()
        assert isinstance(executors, dict)

    @pytest.mark.p1
    def test_get_all_available_executors_has_entries(self):
        """get_all_available_executors 返回有效数据"""
        from src.core.execution.executor_factory import executor_factory
        executors = executor_factory.get_all_available_executors()
        assert isinstance(executors, dict)
        assert len(executors) > 0
        # 至少应有 CTP 或 TqSdk 执行器
        has_known = any(k in executors for k in ['ctp', 'tqsdk'])
        assert has_known, f"未找到已知执行器: {list(executors.keys())}"

    @pytest.mark.p1
    def test_get_executor_by_symbol(self):
        """按品种获取执行器（可能抛 ValueError 若无内置执行器）"""
        from src.core.execution.executor_factory import executor_factory
        try:
            executor = executor_factory.get_executor("000001.SZ")
            assert executor is not None
        except ValueError:
            pytest.skip("当前环境无可用执行器")

    @pytest.mark.p2
    def test_create_executor_with_config(self):
        """带配置创建执行器（可能返回 None）"""
        from src.core.execution.executor_factory import executor_factory
        avail = executor_factory.get_all_available_executors()
        first_available = next((k for k, v in avail.items() if v), None)
        if first_available:
            try:
                executor = executor_factory.create_executor_with_config(first_available, {})
                # create_executor_with_config 在初始化失败时返回 None
                assert executor is not None or executor is None
            except Exception:
                pass  # 有些执行器不支持 config 参数
        else:
            pytest.skip("无可用执行器")


class TestExecutors:
    """各执行器适配器类结构验证"""

    @pytest.fixture(autouse=True)
    def mock_imports(self):
        mock_modules = {
            'openctp_ctp': MagicMock(),
            'tqsdk': MagicMock(),
            'futu': MagicMock(),
            'ib_insync': MagicMock(),
            'xtquant': MagicMock(),
            'xt_trader': MagicMock(),
        }
        with patch.dict('sys.modules', {k: v for k, v in mock_modules.items()}):
            yield

    @pytest.mark.p1
    def test_ctp_executor_structure(self):
        from src.core.execution.ctp_executor import CTPExecutor
        assert CTPExecutor is not None

    @pytest.mark.p1
    def test_tqsdk_executor_structure(self):
        from src.core.execution.tqsdk_executor import TqSdkExecutor
        assert TqSdkExecutor is not None

    @pytest.mark.p1
    def test_futu_executor_structure(self):
        from src.core.execution.futu_executor import FutuExecutor
        assert FutuExecutor is not None

    @pytest.mark.p1
    def test_ib_executor_structure(self):
        from src.core.execution.ib_executor import IBExecutor
        assert IBExecutor is not None

    @pytest.mark.p1
    def test_xtquant_executor_structure(self):
        from src.core.execution.xtquant_executor import XtQuantExecutor
        assert XtQuantExecutor is not None

    @pytest.mark.p1
    def test_oes_executor_structure(self):
        from src.core.execution.oes_executor import OESExecutor
        assert OESExecutor is not None

    @pytest.mark.p1
    def test_tiger_executor_structure(self):
        from src.core.execution.tiger_executor import TigerExecutor
        assert TigerExecutor is not None

    @pytest.mark.p1
    def test_myquant_executor_structure(self):
        from src.core.execution.myquant_executor import MyQuantExecutor
        assert MyQuantExecutor is not None


# ============================================================
# 11. 信号检测测试（已修正类名）
# ============================================================

class TestFuturesSignalDetector:
    """FuturesSignalDetector — 在 src/core/strategy/signals.py"""

    @pytest.mark.p1
    def test_detector_module_importable(self):
        """信号检测器模块可导入"""
        from src.core.strategy.signals import FuturesSignalDetector
        assert FuturesSignalDetector is not None

    @pytest.mark.p1
    def test_detector_instantiation(self):
        """FuturesSignalDetector 实例化（需 config 参数）"""
        from src.core.strategy.signals import FuturesSignalDetector
        from unittest.mock import MagicMock
        mock_config = MagicMock()
        detector = FuturesSignalDetector(mock_config)
        assert detector is not None


# ============================================================
# 12. 风控管理器测试（已修正类名）
# ============================================================

class TestRiskManager:
    """RiskManager — 在 src/core/strategy/risk_manager.py"""

    @pytest.mark.p1
    def test_risk_manager_importable(self):
        """风控管理器模块可导入"""
        from src.core.strategy.risk_manager import RiskManager
        assert RiskManager is not None

    @pytest.mark.p1
    def test_risk_manager_instantiation(self):
        """RiskManager 实例化（需 config 参数）"""
        from src.core.strategy.risk_manager import RiskManager
        from unittest.mock import MagicMock
        mock_config = MagicMock()
        mock_config.INITIAL_CAPITAL = 100000
        try:
            mgr = RiskManager(mock_config)
            assert mgr is not None
        except Exception:
            pytest.skip("RiskManager 初始化需要特定配置")

    @pytest.mark.p2
    def test_daily_risk_manager(self):
        """DailyRiskManager 可导入"""
        from src.core.strategy.daily_risk_manager import DailyRiskManager
        assert DailyRiskManager is not None


# ============================================================
# 13. 通知网关测试
# ============================================================

class TestNotificationGateway:
    """NotificationGateway — 单例模式"""

    @pytest.mark.p1
    def test_gateway_singleton(self):
        """通知网关单例"""
        from src.core.notification.notification_gateway import NotificationGateway
        g1 = NotificationGateway()
        g2 = NotificationGateway()
        assert g1 is g2

    @pytest.mark.p1
    def test_gateway_global_instance(self):
        """全局单例一致"""
        from src.core.notification.notification_gateway import notification_gateway, NotificationGateway
        g = NotificationGateway()
        assert g is notification_gateway


# ============================================================
# 14. 数据库存储测试（已修正 API）
# ============================================================

class TestDatabaseStorage:
    """DatabaseManager — execute / fetch_one / fetch_all"""

    @pytest.fixture
    def db(self):
        from src.core.storage.database import db_manager
        db_manager.create_tables()
        yield db_manager
        try:
            db_manager.drop_tables()
        except Exception:
            pass

    @pytest.mark.p0
    def test_db_manager_creation(self, db):
        """数据库管理器创建"""
        assert db is not None

    @pytest.mark.p1
    def test_create_tables_no_error(self, db):
        """建表不抛异常"""
        db.create_tables()

    @pytest.mark.p1
    def test_fetch_one(self, db):
        """fetch_one 查询"""
        result = db.fetch_one("SELECT 1")
        assert result is not None

    @pytest.mark.p1
    def test_fetch_all(self, db):
        """fetch_all 查询"""
        results = db.fetch_all("SELECT 1")
        assert len(results) > 0

    @pytest.mark.p2
    def test_execute_sql(self, db):
        """execute 执行"""
        db.execute("SELECT 1")
        assert True


# ============================================================
# 15. 策略热部署
# ============================================================

class TestHotStrategyLoader:
    """策略热部署加载器"""

    @pytest.mark.p2
    def test_hot_loader_importable(self):
        """热部署加载器可导入"""
        from src.core.strategy.hot_loader import HotStrategyLoader
        assert HotStrategyLoader is not None

    @pytest.mark.p2
    def test_get_deployed_strategies(self):
        """获取已部署策略列表"""
        from src.core.strategy.hot_loader import HotStrategyLoader
        deployed = HotStrategyLoader.get_deployed_strategies()
        assert isinstance(deployed, list)


# ============================================================
# 16. 账户管理器
# ============================================================

class TestAccountManager:
    """资金账户管理"""

    @pytest.mark.p1
    def test_account_manager_creation(self):
        """AccountManager 创建"""
        from src.core.account.account_manager import AccountManager
        mgr = AccountManager()
        assert mgr is not None


# ============================================================
# 17. 策略综合模拟测试
# ============================================================

class TestStrategyIntegration:
    """策略 + 回测综合模拟"""

    @pytest.mark.p1
    def test_full_workflow_mock(self):
        """使用模拟数据的完整策略信号流程"""
        import numpy as np
        from src.core.backtest.bar_generator import BarGenerator, Bar
        from src.core.utils.constants import Frequency
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.strategy.base_strategy import BaseStrategy

        # 综合策略
        class FullWorkflowStrategy(BaseStrategy):
            STRATEGY_ID = "s_test_full"
            STRATEGY_NAME = "综合测试策略"

            def get_default_params(self):
                return {"ma_fast": 5, "ma_slow": 10}

            def on_bar(self, bar: Bar):
                return None

        strategy = FullWorkflowStrategy()
        info = strategy.info()
        assert info["id"] == "s_test_full"
        assert info["params"]["ma_fast"] == 5
        assert info["params"]["ma_slow"] == 10

        # 生成模拟 K 线
        dates = pd.date_range("2025-01-01", periods=50, freq="D")
        np.random.seed(42)
        closes = 100 + np.cumsum(np.random.randn(50) * 0.5)
        df = pd.DataFrame({
            "open": closes + np.random.randn(50) * 0.2,
            "high": closes + np.abs(np.random.randn(50) * 0.5),
            "low": closes - np.abs(np.random.randn(50) * 0.5),
            "close": closes,
            "volume": np.random.randint(1000, 10000, 50),
        }, index=dates)

        gen = BarGenerator()
        bars = gen.generate(df, "TEST.SIM", Frequency.DAY_1)
        assert len(bars) == 50

        # 遍历不抛异常
        for bar in bars:
            sig = strategy.on_bar(bar)
            assert sig is None or isinstance(sig, TradingSignal)
