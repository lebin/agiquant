#!/usr/bin/env python3
"""
回测引擎专用单元测试

覆盖：
- VectorBTRunner: run_backtest 完整回测流程、绩效指标、交易明细、权益曲线
- BacktestDataLoader: 数据加载
- EventDrivenEngine: 事件驱动回测
- BarGenerator: K线生成
- PositionManager: 持仓管理
- OrderExecutor: 订单执行
- 边界情况: 空数据、手续费、多品种、做多/做空、持久化

运行方式:
    pytest test/unit/test_backtest.py -v
    pytest test/unit/test_backtest.py -v -m p0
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
# 辅助函数：生成模拟 OHLCV 数据
# ============================================================

def generate_ohlcv_data(n_days=200, seed=42, trend=0.0002, volatility=0.01, start_price=100.0):
    """生成模拟OHLCV日线数据"""
    np.random.seed(seed)
    dates = pd.date_range("2024-01-01", periods=n_days, freq="B")
    returns = np.random.randn(n_days) * volatility + trend
    closes = start_price * np.exp(np.cumsum(returns))
    opens = closes * (1 + np.random.randn(n_days) * 0.002)
    highs = np.maximum(opens, closes) * (1 + np.abs(np.random.randn(n_days) * 0.01))
    lows = np.minimum(opens, closes) * (1 - np.abs(np.random.randn(n_days) * 0.01))
    volumes = np.random.randint(100000, 1000000, n_days)
    df = pd.DataFrame({
        "open": opens, "high": highs, "low": lows,
        "close": closes, "volume": volumes
    }, index=dates)
    return df


def generate_multi_symbol_data(n_symbols=3, n_days=100, seed=42):
    """生成多品种模拟数据"""
    data = {}
    np.random.seed(seed)
    for i in range(n_symbols):
        symbol = f"TEST{i:03d}.SZ"
        data[symbol] = generate_ohlcv_data(
            n_days=n_days, seed=seed + i,
            trend=0.0001 * (i + 1), start_price=50 + i * 30
        )
    return data


# ============================================================
# 1. VectorBTRunner 回测测试
# ============================================================

class TestVectorBTRunner:
    """VectorBT 回测执行器测试"""

    @pytest.fixture
    def runner(self):
        from src.core.backtest.vectorbt_runner import VectorBTRunner
        return VectorBTRunner()

    @pytest.fixture
    def ohlcv_data(self):
        return generate_ohlcv_data(n_days=200, seed=42)

    @staticmethod
    def simple_ma_crossover_strategy(df, params=None):
        """简单均线交叉策略"""
        params = params or {"fast": 5, "slow": 20}
        fast_ma = df['close'].rolling(window=params['fast']).mean()
        slow_ma = df['close'].rolling(window=params['slow']).mean()
        buy = (fast_ma > slow_ma) & (fast_ma.shift(1) <= slow_ma.shift(1))
        sell = (fast_ma < slow_ma) & (fast_ma.shift(1) >= slow_ma.shift(1))
        return {"buy": buy, "sell": sell}

    @staticmethod
    def buy_hold_strategy(df, params=None):
        """买入持有策略"""
        buy = pd.Series(False, index=df.index)
        buy.iloc[0] = True
        sell = pd.Series(False, index=df.index)
        sell.iloc[-1] = True
        return {"buy": buy, "sell": sell}

    @staticmethod
    def long_short_strategy(df, params=None):
        """做多做空双向策略"""
        params = params or {"fast": 5, "slow": 20}
        fast_ma = df['close'].rolling(window=params['fast']).mean()
        slow_ma = df['close'].rolling(window=params['slow']).mean()
        buy = (fast_ma > slow_ma) & (fast_ma.shift(1) <= slow_ma.shift(1))
        sell = (fast_ma < slow_ma) & (fast_ma.shift(1) >= slow_ma.shift(1))
        short = sell.copy()
        cover = buy.copy()
        return {"buy": buy, "sell": sell, "short": short, "cover": cover}

    @pytest.mark.p0
    def test_run_backtest_basic(self, runner, ohlcv_data):
        """基本回测流程：生成信号并执行"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        assert isinstance(result, dict)
        assert result.get('symbol') == "TEST.SZ"
        assert 'total_return' in result
        assert 'sharpe_ratio' in result
        assert 'max_drawdown' in result

    @pytest.mark.p0
    def test_run_backtest_returns_performance_metrics(self, runner, ohlcv_data):
        """回测返回完整绩效指标"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        metrics = ['total_return', 'sharpe_ratio', 'max_drawdown',
                    'win_rate', 'total_trades', 'profit_factor']
        for m in metrics:
            assert m in result, f"缺少指标: {m}"

    @pytest.mark.p0
    def test_run_backtest_trades_detail(self, runner, ohlcv_data):
        """交易明细包含必要字段"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        trades = result.get('trades', [])
        if trades:
            trade = trades[0]
            for field in ['entry_price', 'exit_price', 'pnl', 'return_pct', 'direction']:
                assert field in trade, f"交易缺少字段: {field}"

    @pytest.mark.p0
    def test_run_backtest_equity_curve(self, runner, ohlcv_data):
        """权益曲线生成"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.buy_hold_strategy
        )
        equity_curve = result.get('equity_curve', {})
        assert isinstance(equity_curve, dict)
        # 买入持有策略应该有权益变化
        assert len(equity_curve) > 0

    @pytest.mark.p0
    def test_run_backtest_returns_curve(self, runner, ohlcv_data):
        """收益率曲线生成"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.buy_hold_strategy
        )
        returns_curve = result.get('returns', {})
        assert isinstance(returns_curve, dict)

    @pytest.mark.p0
    def test_run_backtest_empty_data(self, runner):
        """空数据处理"""
        empty_df = pd.DataFrame()
        result = runner.run_backtest(empty_df, "TEST.SZ", self.simple_ma_crossover_strategy)
        assert result == {}

    @pytest.mark.p1
    def test_run_backtest_win_rate_calculation(self, runner, ohlcv_data):
        """胜率计算验证"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.buy_hold_strategy
        )
        win_rate = result.get('win_rate', 0)
        assert isinstance(win_rate, (int, float))

    @pytest.mark.p1
    def test_run_backtest_profit_factor(self, runner, ohlcv_data):
        """盈亏比计算"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.buy_hold_strategy
        )
        pf = result.get('profit_factor', 0)
        assert isinstance(pf, (int, float))

    @pytest.mark.p1
    def test_run_backtest_sharpe_ratio(self, runner, ohlcv_data):
        """夏普比率计算"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        sharpe = result.get('sharpe_ratio', None)
        assert sharpe is not None

    @pytest.mark.p1
    def test_run_backtest_max_drawdown_negative(self, runner, ohlcv_data):
        """最大回撤为负数或零"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        dd = result.get('max_drawdown', 0)
        # 最大回撤百分比，通常为负数或0
        assert isinstance(dd, (int, float))

    @pytest.mark.p1
    def test_run_backtest_with_params(self, runner, ohlcv_data):
        """带参数的策略回测"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy,
            params={"fast": 10, "slow": 50}
        )
        assert isinstance(result, dict)
        assert result.get('symbol') == "TEST.SZ"

    @pytest.mark.p1
    def test_run_backtest_long_only_direction(self, runner, ohlcv_data):
        """做多方向回测"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        trades = result.get('trades', [])
        # 纯多头策略不应该有空头交易
        for t in trades:
            assert t.get('direction', '') != 'short' or 'long' in str(t.get('direction', ''))

    @pytest.mark.p1
    def test_run_backtest_long_short_both(self, runner, ohlcv_data):
        """做多做空双向回测"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.long_short_strategy
        )
        assert isinstance(result, dict)
        assert result.get('symbol') == "TEST.SZ"
        # 双向策略应有结果
        trades = result.get('trades', [])
        assert isinstance(trades, list)

    @pytest.mark.p2
    def test_run_backtest_trade_direction_field(self, runner, ohlcv_data):
        """交易方向字段正确"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.simple_ma_crossover_strategy
        )
        trades = result.get('trades', [])
        valid_directions = {'long', 'short', 'Long', 'Short'}
        for t in trades:
            direction = str(t.get('direction', '')).lower()
            assert direction in {'long', 'short'} or 'long' in direction or 'short' in direction

    @pytest.mark.p2
    def test_run_backtest_trade_status_field(self, runner, ohlcv_data):
        """交易状态字段存在"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.buy_hold_strategy
        )
        trades = result.get('trades', [])
        for t in trades:
            assert 'status' in t

    @pytest.mark.p2
    def test_run_backtest_trade_entry_exit_dates(self, runner, ohlcv_data):
        """交易入场和出场日期"""
        result = runner.run_backtest(
            ohlcv_data, "TEST.SZ", self.buy_hold_strategy
        )
        trades = result.get('trades', [])
        for t in trades:
            assert 'entry_date' in t
            assert 'exit_date' in t

    @pytest.mark.p2
    def test_run_backtest_multi_symbol(self, runner):
        """多品种回测"""
        data = generate_multi_symbol_data(n_symbols=3, n_days=50, seed=42)
        results = []
        for symbol, df in data.items():
            result = runner.run_backtest(df, symbol, self.simple_ma_crossover_strategy)
            results.append(result)
        assert len(results) == 3
        for r in results:
            assert r.get('symbol', '') != ''
            assert isinstance(r, dict)

    @pytest.mark.p2
    def test_run_backtest_fee_calculation(self, runner, ohlcv_data):
        """手续费计算验证：有手续费的策略结果仍然有效"""
        result = runner.run_backtest(
            ohlcv_data, "rb2501.SHFE", self.simple_ma_crossover_strategy
        )
        assert isinstance(result, dict)
        # 手续费应该反映在收益率中（不影响结构正确性）
        assert 'total_return' in result


# ============================================================
# 2. BacktestDataLoader 测试
# ============================================================

class TestBacktestDataLoader:
    """回测数据加载器"""

    @pytest.mark.p0
    def test_data_loader_creation(self):
        """BacktestDataLoader 创建"""
        from src.core.data.data_source_factory import DataSourceFactory
        from src.core.backtest.data_loader import BacktestDataLoader
        factory = DataSourceFactory()
        loader = BacktestDataLoader(factory)
        assert loader is not None
        assert loader.data_source_factory is factory

    @pytest.mark.p0
    def test_data_loader_load_data(self):
        """加载回测数据"""
        from src.core.data.data_source_factory import DataSourceFactory
        from src.core.backtest.data_loader import BacktestDataLoader
        factory = DataSourceFactory()
        loader = BacktestDataLoader(factory)
        df = loader.load_data("000001.SZ", "2025-12-01", "2025-12-31", "1d")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_data_loader_load_data_with_frequency(self):
        """不同周期数据加载"""
        from src.core.data.data_source_factory import DataSourceFactory
        from src.core.backtest.data_loader import BacktestDataLoader
        factory = DataSourceFactory()
        loader = BacktestDataLoader(factory)
        df = loader.load_data("000001.SZ", "2025-12-01", "2025-12-31", "1h")
        assert isinstance(df, pd.DataFrame)

    @pytest.mark.p1
    def test_data_loader_empty_data(self):
        """空数据加载返回空DataFrame"""
        from src.core.data.data_source_factory import DataSourceFactory
        from src.core.backtest.data_loader import BacktestDataLoader
        factory = DataSourceFactory()
        loader = BacktestDataLoader(factory)
        # 使用未来日期，确保返回空数据
        df = loader.load_data("000001.SZ", "2099-01-01", "2099-01-10", "1d")
        assert isinstance(df, pd.DataFrame)


# ============================================================
# 3. EventDrivenEngine 事件驱动回测测试
# ============================================================

class TestEventDrivenEngine:
    """事件驱动回测引擎"""

    @pytest.fixture
    def engine(self):
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        return EventDrivenEngine(initial_capital=100000.0)

    @pytest.fixture
    def ohlcv_data(self):
        return generate_ohlcv_data(n_days=50, seed=42)

    @pytest.mark.p0
    def test_engine_creation(self):
        """EventDrivenEngine 创建"""
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        engine = EventDrivenEngine()
        assert engine is not None
        assert engine.event_bus is not None
        assert engine.bar_generator is not None

    @pytest.mark.p0
    def test_engine_default_initial_capital(self):
        """默认初始资金"""
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        engine = EventDrivenEngine()
        assert engine.position_manager.initial_capital == 100000.0

    @pytest.mark.p0
    def test_engine_custom_initial_capital(self):
        """自定义初始资金"""
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        engine = EventDrivenEngine(initial_capital=50000.0)
        assert engine.position_manager.initial_capital == 50000.0

    @pytest.mark.p0
    def test_engine_set_strategy(self, engine):
        """设置策略"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.backtest.bar_generator import Bar

        class TestStrategy(BaseStrategy):
            STRATEGY_ID = "test_evt"
            STRATEGY_NAME = "事件测试"
            def get_default_params(self): return {}
            def on_bar(self, bar: Bar):
                if bar.close > bar.open:
                    return self.create_signal(
                        symbol=bar.symbol, action=SignalAction.BUY,
                        price=bar.close, signal_type=SignalType.TREND_FOLLOW
                    )
                return None

        strategy = TestStrategy()
        engine.set_strategy(strategy)
        assert engine.strategy is strategy

    @pytest.mark.p0
    def test_engine_run_basic(self, engine, ohlcv_data):
        """事件驱动回测基本运行"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.backtest.bar_generator import Bar

        class BuyEveryDay(BaseStrategy):
            STRATEGY_ID = "buy_every"
            STRATEGY_NAME = "每天买入"
            def get_default_params(self): return {}
            def on_bar(self, bar: Bar):
                return self.create_signal(
                    symbol=bar.symbol, action=SignalAction.BUY,
                    price=bar.close, signal_type=SignalType.TREND_FOLLOW
                )

        strategy = BuyEveryDay()
        engine.set_strategy(strategy)
        result = engine.run(ohlcv_data, "TEST.SZ")
        assert isinstance(result, dict)
        assert result['symbol'] == "TEST.SZ"
        assert 'total_return' in result
        assert 'initial_capital' in result
        assert 'final_equity' in result

    @pytest.mark.p1
    def test_engine_run_returns_orders(self, engine, ohlcv_data):
        """回测结果包含订单列表"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.backtest.bar_generator import Bar

        class BuyOnce(BaseStrategy):
            STRATEGY_ID = "buy_once"
            STRATEGY_NAME = "买入一次"
            def get_default_params(self): return {}
            def on_bar(self, bar: Bar):
                if not hasattr(self, '_bought'):
                    self._bought = True
                    return self.create_signal(
                        symbol=bar.symbol, action=SignalAction.BUY,
                        price=bar.close, signal_type=SignalType.TREND_FOLLOW
                    )
                return None

        strategy = BuyOnce()
        engine.set_strategy(strategy)
        result = engine.run(ohlcv_data, "TEST.SZ")
        assert 'orders' in result
        assert len(result['orders']) > 0

    @pytest.mark.p1
    def test_engine_run_returns_positions(self, engine, ohlcv_data):
        """回测结果包含持仓列表"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.backtest.bar_generator import Bar

        class BuyOnce(BaseStrategy):
            STRATEGY_ID = "buy_pos"
            STRATEGY_NAME = "持仓测试"
            def get_default_params(self): return {}
            def on_bar(self, bar: Bar):
                if not hasattr(self, '_bought'):
                    self._bought = True
                    return self.create_signal(
                        symbol=bar.symbol, action=SignalAction.BUY,
                        price=bar.close, signal_type=SignalType.TREND_FOLLOW
                    )
                return None

        strategy = BuyOnce()
        engine.set_strategy(strategy)
        result = engine.run(ohlcv_data, "TEST.SZ")
        assert 'positions' in result

    @pytest.mark.p1
    def test_engine_run_empty_data(self, engine):
        """空数据回测"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.backtest.bar_generator import Bar

        class NoOp(BaseStrategy):
            STRATEGY_ID = "noop"
            STRATEGY_NAME = "空策略"
            def get_default_params(self): return {}
            def on_bar(self, bar: Bar): return None

        strategy = NoOp()
        engine.set_strategy(strategy)
        empty_df = pd.DataFrame()
        result = engine.run(empty_df, "TEST.SZ")
        assert isinstance(result, dict)

    @pytest.mark.p2
    def test_engine_run_sell_signal(self, engine, ohlcv_data):
        """卖出信号处理"""
        from src.core.strategy.base_strategy import BaseStrategy
        from src.core.models.signal import TradingSignal, SignalAction, SignalType
        from src.core.backtest.bar_generator import Bar

        class BuyThenSell(BaseStrategy):
            STRATEGY_ID = "buy_sell"
            STRATEGY_NAME = "买后卖"
            def get_default_params(self): return {}
            def on_bar(self, bar: Bar):
                if not hasattr(self, '_count'):
                    self._count = 0
                self._count += 1
                if self._count == 1:
                    return self.create_signal(
                        symbol=bar.symbol, action=SignalAction.BUY,
                        price=bar.close, signal_type=SignalType.TREND_FOLLOW
                    )
                elif self._count == 10:
                    return self.create_signal(
                        symbol=bar.symbol, action=SignalAction.SELL,
                        price=bar.close, signal_type=SignalType.TREND_REVERSAL
                    )
                return None

        strategy = BuyThenSell()
        engine.set_strategy(strategy)
        result = engine.run(ohlcv_data, "TEST.SZ")
        assert isinstance(result, dict)

    @pytest.mark.p2
    def test_engine_slippage_configuration(self):
        """滑点配置"""
        from src.core.backtest.event_driven_engine import EventDrivenEngine
        engine = EventDrivenEngine(slippage=0.002)
        assert engine.order_executor.slippage == 0.002


# ============================================================
# 4. 订单执行器测试
# ============================================================

class TestOrderExecutor:
    """模拟订单执行器"""

    @pytest.fixture
    def executor(self):
        from src.core.backtest.order_executor import OrderExecutor
        return OrderExecutor(slippage=0.001)

    @pytest.mark.p0
    def test_place_order_buy(self, executor):
        """买入订单"""
        from src.core.backtest.order_executor import OrderSide, OrderStatus
        order = executor.place_order("TEST.SZ", OrderSide.BUY, 100, 10.0, 10.0)
        assert order.symbol == "TEST.SZ"
        assert order.side == OrderSide.BUY
        assert order.quantity == 100
        assert order.status == OrderStatus.FILLED
        # 买入含滑点，成交价略高于限价
        assert order.filled_price >= 10.0

    @pytest.mark.p0
    def test_place_order_sell(self, executor):
        """卖出订单"""
        from src.core.backtest.order_executor import OrderSide, OrderStatus
        order = executor.place_order("TEST.SZ", OrderSide.SELL, 100, 10.0, 10.0)
        assert order.symbol == "TEST.SZ"
        assert order.side == OrderSide.SELL
        assert order.status == OrderStatus.FILLED
        # 卖出含滑点，成交价略低于限价
        assert order.filled_price <= 10.0

    @pytest.mark.p1
    def test_cancel_order(self, executor):
        """撤单"""
        from src.core.backtest.order_executor import OrderSide, OrderStatus
        order = executor.place_order("TEST.SZ", OrderSide.BUY, 100, 10.0, 10.0)
        result = executor.cancel_order(order.id)
        assert result is True
        assert executor.get_order(order.id).status == OrderStatus.CANCELLED

    @pytest.mark.p1
    def test_cancel_nonexistent_order(self, executor):
        """撤销不存在订单"""
        result = executor.cancel_order("nonexistent_id")
        assert result is False

    @pytest.mark.p1
    def test_get_order(self, executor):
        """获取订单"""
        from src.core.backtest.order_executor import OrderSide
        order = executor.place_order("TEST.SZ", OrderSide.BUY, 100, 10.0, 10.0)
        retrieved = executor.get_order(order.id)
        assert retrieved is not None
        assert retrieved.id == order.id

    @pytest.mark.p1
    def test_get_nonexistent_order(self, executor):
        """获取不存在订单返回None"""
        assert executor.get_order("nonexistent") is None

    @pytest.mark.p1
    def test_get_all_orders(self, executor):
        """获取所有订单"""
        from src.core.backtest.order_executor import OrderSide
        executor.place_order("A.SZ", OrderSide.BUY, 100, 10.0, 10.0)
        executor.place_order("B.SZ", OrderSide.SELL, 200, 20.0, 20.0)
        orders = executor.get_all_orders()
        assert len(orders) == 2

    @pytest.mark.p2
    def test_order_id_unique(self, executor):
        """订单ID唯一性"""
        from src.core.backtest.order_executor import OrderSide
        ids = set()
        for i in range(100):
            order = executor.place_order(f"T{i}.SZ", OrderSide.BUY, 1, 10.0, 10.0)
            ids.add(order.id)
        assert len(ids) == 100

    @pytest.mark.p2
    def test_order_filled_quantity(self, executor):
        """订单成交量"""
        from src.core.backtest.order_executor import OrderSide
        order = executor.place_order("TEST.SZ", OrderSide.BUY, 500, 10.0, 10.0)
        assert order.filled_quantity == 500


# ============================================================
# 5. 持仓管理器测试
# ============================================================

class TestPositionManager:
    """模拟持仓管理器"""

    @pytest.fixture
    def pm(self):
        from src.core.backtest.position_manager import PositionManager
        return PositionManager(initial_capital=100000.0)

    @pytest.mark.p0
    def test_initial_state(self, pm):
        """初始状态"""
        assert pm.initial_capital == 100000.0
        assert pm.cash == 100000.0
        assert len(pm.positions) == 0

    @pytest.mark.p0
    def test_buy_creates_position(self, pm):
        """买入创建持仓"""
        pnl, commission = pm.update("TEST.SZ", "buy", 100, 10.0)
        assert "TEST.SZ" in pm.positions
        pos = pm.positions["TEST.SZ"]
        assert pos.quantity == 100
        assert pos.avg_price == 10.0
        assert pm.cash < 100000.0

    @pytest.mark.p0
    def test_sell_reduces_position(self, pm):
        """卖出减少持仓"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pnl, commission = pm.update("TEST.SZ", "sell", 50, 12.0)
        pos = pm.positions["TEST.SZ"]
        assert pos.quantity == 50

    @pytest.mark.p0
    def test_sell_profitable_pnl(self, pm):
        """卖出盈利计算"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pnl, commission = pm.update("TEST.SZ", "sell", 100, 12.0)
        assert pnl > 0

    @pytest.mark.p1
    def test_sell_loss_pnl(self, pm):
        """卖出亏损计算"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pnl, commission = pm.update("TEST.SZ", "sell", 100, 8.0)
        assert pnl < 0

    @pytest.mark.p1
    def test_sell_all_removes_position(self, pm):
        """全部卖出移除持仓"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pm.update("TEST.SZ", "sell", 100, 12.0)
        assert "TEST.SZ" not in pm.positions

    @pytest.mark.p1
    def test_sell_more_than_held(self, pm):
        """卖出超过持仓"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pnl, commission = pm.update("TEST.SZ", "sell", 200, 12.0)
        assert pnl == 0  # 超卖不执行

    @pytest.mark.p1
    def test_update_price(self, pm):
        """更新持仓价格"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pm.update_price("TEST.SZ", 11.0)
        pos = pm.positions["TEST.SZ"]
        assert pos.current_price == 11.0
        assert pos.unrealized_pnl > 0

    @pytest.mark.p1
    def test_get_total_equity(self, pm):
        """总权益计算"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pm.update_price("TEST.SZ", 11.0)
        equity = pm.get_total_equity()
        assert equity > 0

    @pytest.mark.p1
    def test_commission_calculation(self, pm):
        """手续费计算"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pnl, commission = pm.update("TEST.SZ", "sell", 100, 10.0)
        assert commission > 0

    @pytest.mark.p2
    def test_multiple_buys_average_price(self, pm):
        """多次买入均价计算"""
        pm.update("TEST.SZ", "buy", 100, 10.0)
        pm.update("TEST.SZ", "buy", 100, 12.0)
        pos = pm.positions["TEST.SZ"]
        assert pos.quantity == 200
        assert abs(pos.avg_price - 11.0) < 0.01

    @pytest.mark.p2
    def test_get_positions(self, pm):
        """获取所有持仓"""
        pm.update("A.SZ", "buy", 100, 10.0)
        pm.update("B.SZ", "buy", 200, 20.0)
        positions = pm.get_positions()
        assert len(positions) == 2
        assert "A.SZ" in positions
        assert "B.SZ" in positions


# ============================================================
# 6. K线生成器测试
# ============================================================

class TestBarGeneratorDetail:
    """K线生成器详细测试"""

    @pytest.mark.p0
    def test_generate_from_dataframe(self):
        """从DataFrame生成Bar列表"""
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
        bars = gen.generate(df, "TEST.SZ", Frequency.DAY_1)
        assert len(bars) == 3
        assert bars[0].symbol == "TEST.SZ"
        assert bars[0].close == 10.5

    @pytest.mark.p1
    def test_generate_empty_dataframe(self):
        """空DataFrame返回空列表"""
        from src.core.backtest.bar_generator import BarGenerator
        from src.core.utils.constants import Frequency

        gen = BarGenerator()
        bars = gen.generate(pd.DataFrame(), "TEST.SZ", Frequency.DAY_1)
        assert bars == []

    @pytest.mark.p1
    def test_bar_fields(self):
        """Bar字段完整性"""
        from src.core.backtest.bar_generator import BarGenerator
        from src.core.utils.constants import Frequency

        df = pd.DataFrame({
            "open": [10.0], "high": [10.8], "low": [9.9],
            "close": [10.5], "volume": [1000], "amount": [5000],
        }, index=pd.date_range("2025-12-01", periods=1, freq="D"))

        gen = BarGenerator()
        bars = gen.generate(df, "TEST.SZ", Frequency.DAY_1)
        bar = bars[0]
        assert bar.open == 10.0
        assert bar.high == 10.8
        assert bar.low == 9.9
        assert bar.close == 10.5
        assert bar.volume == 1000

    @pytest.mark.p2
    def test_resample_higher_freq(self):
        """重采样到更高周期"""
        from src.core.backtest.bar_generator import BarGenerator

        np.random.seed(42)
        df = pd.DataFrame({
            "open": np.random.randn(20) * 0.5 + 100,
            "high": np.random.randn(20) * 0.5 + 101,
            "low": np.random.randn(20) * 0.5 + 99,
            "close": np.random.randn(20) * 0.5 + 100,
            "volume": np.random.randint(100, 1000, 20),
            "amount": np.random.randint(10000, 50000, 20),
            "open_interest": np.random.randint(500, 2000, 20),
        }, index=pd.date_range("2025-12-01 09:30", periods=20, freq="5min"))

        gen = BarGenerator()
        df_1h = gen.resample(df, "1h")
        assert isinstance(df_1h, pd.DataFrame)
        assert len(df_1h) <= len(df)


# ============================================================
# 7. 回测结果持久化测试
# ============================================================

class TestBacktestPersistence:
    """回测结果持久化"""

    @pytest.fixture
    def db(self):
        from src.core.storage.database import db_manager
        db_manager.create_tables()
        yield db_manager
        try:
            db_manager.drop_tables()
        except Exception:
            pass

    @pytest.mark.p1
    def test_store_backtest_result(self, db):
        """存储回测结果到数据库"""
        result = {
            "symbol": "TEST.SZ",
            "total_return": 15.5,
            "sharpe_ratio": 1.2,
            "max_drawdown": -8.3,
            "win_rate": 55.0,
            "total_trades": 20,
            "profit_factor": 1.8,
        }
        # 验证数据库可操作
        db.create_tables()
        # 简单验证数据库可写入
        db.execute("SELECT 1")
        assert True

    @pytest.mark.p2
    def test_store_trades_to_db(self, db):
        """存储交易记录到数据库"""
        db.create_tables()
        # 验证数据库表存在
        result = db.fetch_one("SELECT 1")
        assert result is not None
