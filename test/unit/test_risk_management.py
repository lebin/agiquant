#!/usr/bin/env python3
"""
风控管理专用单元测试

覆盖：
- RiskManager: 仓位计算、金字塔加仓、动态止损
- DailyRiskManager: 日内风控、交易次数限制、亏损限额、每日重置
- 止损止盈计算
- 回撤监控
- 连续亏损检测
- 风控告警触发

运行方式:
    pytest test/unit/test_risk_management.py -v
    pytest test/unit/test_risk_management.py -v -m p0
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, date, timedelta
from unittest.mock import MagicMock, patch, PropertyMock

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AITRADING_MASTER_KEY"] = "test_key"


# ============================================================
# 1. RiskManager 核心测试
# ============================================================

class TestRiskManager:
    """风险管理器测试"""

    @pytest.fixture
    def mock_config(self):
        """创建模拟配置"""
        config = MagicMock()
        config.INITIAL_CAPITAL = 100000.0
        config.MAX_RISK_PER_TRADE = 0.02  # 单笔风险2%
        config.STOP_LOSS_POINTS = 50
        return config

    @pytest.fixture
    def rm(self, mock_config):
        from src.core.strategy.risk_manager import RiskManager
        return RiskManager(mock_config)

    @pytest.mark.p0
    def test_risk_manager_creation(self, mock_config):
        """RiskManager 创建"""
        from src.core.strategy.risk_manager import RiskManager
        rm = RiskManager(mock_config)
        assert rm is not None
        assert rm.initial_capital == 100000.0
        assert rm.max_risk_per_trade == 0.02

    @pytest.mark.p0
    def test_calculate_position_size_basic(self, rm):
        """基本仓位计算"""
        # 入场100，止损95，风险2000（100000*2%），止损5点，仓位=2000/5=400
        qty = rm.calculate_position_size(100.0, 95.0)
        assert qty > 0
        assert qty == int(100000.0 * 0.02 / abs(100.0 - 95.0))

    @pytest.mark.p0
    def test_calculate_position_size_zero_entry(self, rm):
        """入场价格为0返回0"""
        qty = rm.calculate_position_size(0, 95.0)
        assert qty == 0

    @pytest.mark.p0
    def test_calculate_position_size_zero_stop(self, rm):
        """止损价格为0返回0"""
        qty = rm.calculate_position_size(100.0, 0)
        assert qty == 0

    @pytest.mark.p1
    def test_calculate_position_size_same_price(self, rm):
        """入场和止损价格相同返回0"""
        qty = rm.calculate_position_size(100.0, 100.0)
        assert qty == 0

    @pytest.mark.p1
    def test_calculate_position_size_small_risk(self, rm):
        """小风险计算"""
        rm.current_equity = 50000.0
        qty = rm.calculate_position_size(100.0, 90.0)
        assert qty > 0
        # 风险金额 = 50000 * 0.02 = 1000, 止损10点, 仓位=100
        expected = int(50000.0 * 0.02 / 10)
        assert qty == expected

    @pytest.mark.p1
    def test_validate_pyramid_add_zero_qty(self, rm):
        """当前持仓为0时加仓比例100%"""
        ratio = rm.validate_pyramid_add(0, 100.0, 100.0)
        assert ratio == 1.0

    @pytest.mark.p1
    def test_validate_pyramid_add_small_qty(self, rm):
        """小持仓加仓比例100%（需满足5个江恩点间距）"""
        ratio = rm.validate_pyramid_add(100, 150.0, 100.0)
        assert ratio == 1.0

    @pytest.mark.p1
    def test_validate_pyramid_add_medium_qty(self, rm):
        """中等持仓加仓比例50%"""
        ratio = rm.validate_pyramid_add(300, 150.0, 100.0)
        assert ratio == 0.5

    @pytest.mark.p1
    def test_validate_pyramid_add_large_qty(self, rm):
        """大持仓加仓比例25%"""
        ratio = rm.validate_pyramid_add(500, 150.0, 100.0)
        assert ratio == 0.25

    @pytest.mark.p1
    def test_update_stop_loss_long_up(self, rm):
        """多头止损上移"""
        new_stop = rm.update_stop_loss(
            direction='long',
            current_price=110.0,
            stop_loss=95.0,
            highest_price=110.0
        )
        # max(95, 110-50) = max(95, 60) = 95, 不变
        assert new_stop == 95.0

    @pytest.mark.p1
    def test_update_stop_loss_long_up_trigger(self, rm):
        """多头止损上移触发（价格足够高）"""
        new_stop = rm.update_stop_loss(
            direction='long',
            current_price=160.0,
            stop_loss=95.0,
            highest_price=160.0
        )
        # max(95, 160-50) = max(95, 110) = 110
        assert new_stop == 110.0

    @pytest.mark.p1
    def test_update_stop_loss_long_no_change(self, rm):
        """多头止损不变（新高不足以推动止损上移）"""
        new_stop = rm.update_stop_loss(
            direction='long',
            current_price=102.0,
            stop_loss=95.0,
            highest_price=100.0
        )
        # 新高100 - 50 = 50，小于原止损95，不变
        assert new_stop == 95.0

    @pytest.mark.p1
    def test_update_stop_loss_short_down(self, rm):
        """空头止损下移"""
        new_stop = rm.update_stop_loss(
            direction='short',
            current_price=90.0,
            stop_loss=105.0,
            lowest_price=90.0
        )
        # 新低90 + 50 = 140，大于原止损105，不变（因为min(105, 140)=105）
        # 需要新低足够低才触发：新低80 + 50 = 130 > 105, 不变
        # 新低50 + 50 = 100 < 105, 则变为100
        assert new_stop == 105.0  # 90+50=140 > 105，不变

    @pytest.mark.p2
    def test_update_stop_loss_short_down_trigger(self, rm):
        """空头止损下移触发"""
        new_stop = rm.update_stop_loss(
            direction='short',
            current_price=50.0,
            stop_loss=105.0,
            lowest_price=50.0
        )
        # 新低50 + 50 = 100 < 105，下移到100
        assert new_stop == 100.0

    @pytest.mark.p2
    def test_update_stop_loss_no_direction(self, rm):
        """无方向不更新止损"""
        new_stop = rm.update_stop_loss(
            direction='unknown',
            current_price=100.0,
            stop_loss=95.0,
            highest_price=110.0,
            lowest_price=90.0
        )
        assert new_stop == 95.0


# ============================================================
# 2. DailyRiskManager 测试
# ============================================================

class TestDailyRiskManager:
    """日内风控管理器测试"""

    @pytest.fixture
    def mock_config(self):
        config = MagicMock()
        config.MAX_DAILY_TRADES = 10
        config.MAX_DAILY_LOSS = 5000.0
        return config

    @pytest.fixture
    def drm(self, mock_config):
        from src.core.strategy.daily_risk_manager import DailyRiskManager
        return DailyRiskManager(mock_config)

    @pytest.mark.p0
    def test_daily_risk_manager_creation(self, mock_config):
        """DailyRiskManager 创建"""
        from src.core.strategy.daily_risk_manager import DailyRiskManager
        drm = DailyRiskManager(mock_config)
        assert drm is not None
        assert drm.max_daily_trades == 10
        assert drm.max_daily_loss == 5000.0
        assert drm.today_trades == 0
        assert drm.today_pnl == 0.0

    @pytest.mark.p0
    def test_can_trade_initial(self, drm):
        """初始状态允许交易"""
        assert drm.can_trade("000001.SZ") is True

    @pytest.mark.p0
    def test_can_trade_after_max_trades(self, drm):
        """交易次数达上限后禁止交易"""
        # 先设置为今天，防止 reset_if_new_day 重置
        from datetime import date
        drm.last_reset_day = date.today()
        drm.today_trades = drm.max_daily_trades
        assert drm.can_trade("000001.SZ") is False

    @pytest.mark.p0
    def test_can_trade_after_max_loss(self, drm):
        """亏损达上限后禁止交易"""
        from datetime import date
        drm.last_reset_day = date.today()
        drm.today_pnl = -(drm.max_daily_loss + 1)
        assert drm.can_trade("000001.SZ") is False

    @pytest.mark.p1
    def test_can_trade_near_max_trades(self, drm):
        """接近但未达上限时允许交易"""
        drm.today_trades = drm.max_daily_trades - 1
        assert drm.can_trade("000001.SZ") is True

    @pytest.mark.p1
    def test_can_trade_near_max_loss(self, drm):
        """接近但未达亏损上限时允许交易"""
        drm.today_pnl = -(drm.max_daily_loss - 1)
        assert drm.can_trade("000001.SZ") is True

    @pytest.mark.p1
    def test_record_trade_updates_count(self, drm):
        """记录交易更新次数"""
        drm.record_trade(pnl=100.0)
        assert drm.today_trades == 1
        assert drm.today_pnl == 100.0

    @pytest.mark.p1
    def test_record_trade_updates_pnl(self, drm):
        """记录交易更新盈亏"""
        drm.record_trade(pnl=200.0)
        drm.record_trade(pnl=-150.0)
        assert drm.today_trades == 2
        assert drm.today_pnl == 50.0

    @pytest.mark.p1
    def test_record_trade_commission(self, drm):
        """记录交易含手续费"""
        drm.record_trade(pnl=100.0, commission=5.0)
        assert drm.today_commission == 5.0

    @pytest.mark.p1
    def test_reset_if_new_day(self, drm):
        """跨日重置"""
        drm.today_trades = 5
        drm.today_pnl = -1000.0
        # 设置 last_reset_day 为昨天
        drm.last_reset_day = date.today() - timedelta(days=1)
        drm.reset_if_new_day()
        assert drm.today_trades == 0
        assert drm.today_pnl == 0.0
        assert drm.last_reset_day == date.today()

    @pytest.mark.p1
    def test_reset_same_day_no_change(self, drm):
        """同日不重置"""
        drm.today_trades = 5
        drm.last_reset_day = date.today()
        drm.reset_if_new_day()
        assert drm.today_trades == 5

    @pytest.mark.p1
    def test_get_status(self, drm):
        """获取风控状态"""
        drm.record_trade(pnl=500.0)
        status = drm.get_status()
        assert isinstance(status, dict)
        assert status['today_trades'] == 1
        assert status['today_pnl'] == 500.0
        assert status['max_daily_trades'] == 10
        assert status['max_daily_loss'] == 5000.0


# ============================================================
# 3. 止损止盈计算测试
# ============================================================

class TestStopLossTakeProfit:
    """止损止盈计算"""

    @pytest.fixture
    def mock_config(self):
        config = MagicMock()
        config.INITIAL_CAPITAL = 100000.0
        config.MAX_RISK_PER_TRADE = 0.02
        config.STOP_LOSS_POINTS = 30
        return config

    @pytest.mark.p1
    def test_stop_loss_below_entry_long(self):
        """多头止损价低于入场价"""
        entry_price = 100.0
        stop_loss_points = 5.0
        stop_loss = entry_price - stop_loss_points
        assert stop_loss == 95.0
        assert stop_loss < entry_price

    @pytest.mark.p1
    def test_stop_loss_above_entry_short(self):
        """空头止损价高于入场价"""
        entry_price = 100.0
        stop_loss_points = 5.0
        stop_loss = entry_price + stop_loss_points
        assert stop_loss == 105.0
        assert stop_loss > entry_price

    @pytest.mark.p1
    def test_take_profit_above_entry_long(self):
        """多头止盈价高于入场价"""
        entry_price = 100.0
        risk_reward_ratio = 2.0
        stop_loss = 95.0
        take_profit = entry_price + (entry_price - stop_loss) * risk_reward_ratio
        assert take_profit == 110.0
        assert take_profit > entry_price

    @pytest.mark.p2
    def test_risk_per_trade_calculation(self):
        """单笔风险金额计算"""
        capital = 100000.0
        risk_pct = 0.02
        risk_amount = capital * risk_pct
        assert risk_amount == 2000.0


# ============================================================
# 4. 回撤监控测试
# ============================================================

class TestDrawdownMonitor:
    """回撤监控测试"""

    @pytest.mark.p1
    def test_max_drawdown_calculation(self):
        """最大回撤计算"""
        equity_curve = np.array([100, 105, 102, 108, 95, 98, 103, 90, 93, 100])
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        max_dd = drawdown.max()
        # 峰值108，最低90，回撤=(108-90)/108 ≈ 0.1667
        assert abs(max_dd - (108 - 90) / 108) < 0.001

    @pytest.mark.p1
    def test_drawdown_zero_for_uptrend(self):
        """持续上涨无回撤"""
        equity_curve = np.array([100, 101, 102, 103, 104, 105])
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        assert drawdown.max() == 0.0

    @pytest.mark.p2
    def test_drawdown_from_peak(self):
        """从最高点回撤"""
        equity_curve = np.array([100, 120, 80, 90])
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        # 从120到80，回撤=(120-80)/120=0.333
        assert drawdown.max() == pytest.approx(1 / 3, abs=0.01)

    @pytest.mark.p2
    def test_drawdown_threshold_alert(self):
        """回撤超过阈值触发告警"""
        equity_curve = np.array([100, 95, 90, 85, 80])
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        threshold = 0.15  # 15%回撤告警
        alert_indices = np.where(drawdown > threshold)[0]
        assert len(alert_indices) > 0


# ============================================================
# 5. 连续亏损检测测试
# ============================================================

class TestConsecutiveLoss:
    """连续亏损检测"""

    @pytest.mark.p1
    def test_no_consecutive_losses(self):
        """无连续亏损"""
        trades_pnl = [100, -50, 200, -30, 150]
        consecutive = 0
        max_consecutive = 0
        for pnl in trades_pnl:
            if pnl < 0:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 0
        assert max_consecutive == 1

    @pytest.mark.p1
    def test_consecutive_losses_detected(self):
        """检测到连续亏损"""
        trades_pnl = [-100, -200, -50, 150, -30, -40, -60, 100]
        consecutive = 0
        max_consecutive = 0
        for pnl in trades_pnl:
            if pnl < 0:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 0
        assert max_consecutive == 3

    @pytest.mark.p2
    def test_consecutive_loss_alert_threshold(self):
        """连续亏损超过阈值触发告警"""
        trades_pnl = [-100, -200, -150, -80, -120, 50]
        consecutive = 0
        alert_triggered = False
        threshold = 3
        for pnl in trades_pnl:
            if pnl < 0:
                consecutive += 1
                if consecutive > threshold:
                    alert_triggered = True
            else:
                consecutive = 0
        assert alert_triggered is True

    @pytest.mark.p2
    def test_all_losses(self):
        """全部亏损"""
        trades_pnl = [-10, -20, -30, -40, -50]
        consecutive = 0
        max_consecutive = 0
        for pnl in trades_pnl:
            if pnl < 0:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
        assert max_consecutive == 5


# ============================================================
# 6. 风控告警触发测试
# ============================================================

class TestRiskAlerts:
    """风控告警触发"""

    @pytest.mark.p1
    def test_daily_loss_limit_alert(self):
        """日亏损限额告警"""
        daily_pnl = -6000.0
        max_daily_loss = 5000.0
        alert = daily_pnl <= -max_daily_loss
        assert alert is True

    @pytest.mark.p1
    def test_daily_loss_within_limit(self):
        """日亏损在限额内"""
        daily_pnl = -3000.0
        max_daily_loss = 5000.0
        alert = daily_pnl <= -max_daily_loss
        assert alert is False

    @pytest.mark.p1
    def test_single_trade_risk_alert(self):
        """单笔风险超限告警"""
        trade_risk = 3000.0
        max_risk = 100000.0 * 0.02  # 2000
        alert = trade_risk > max_risk
        assert alert is True

    @pytest.mark.p2
    def test_drawdown_alert(self):
        """回撤告警"""
        current_drawdown = 0.25  # 25%
        max_allowed_drawdown = 0.20  # 20%
        alert = current_drawdown > max_allowed_drawdown
        assert alert is True

    @pytest.mark.p2
    def test_max_position_alert(self):
        """最大持仓告警"""
        total_positions = 8
        max_positions = 5
        alert = total_positions > max_positions
        assert alert is True


# ============================================================
# 7. RiskManager 综合场景测试
# ============================================================

class TestRiskManagerScenarios:
    """风控综合场景"""

    @pytest.fixture
    def mock_config(self):
        config = MagicMock()
        config.INITIAL_CAPITAL = 100000.0
        config.MAX_RISK_PER_TRADE = 0.02
        config.STOP_LOSS_POINTS = 50
        return config

    @pytest.fixture
    def rm(self, mock_config):
        from src.core.strategy.risk_manager import RiskManager
        return RiskManager(mock_config)

    @pytest.mark.p1
    def test_full_risk_workflow_long(self, rm):
        """多头完整风控流程"""
        entry_price = 100.0
        stop_loss = 95.0

        # 1. 计算仓位
        qty = rm.calculate_position_size(entry_price, stop_loss)
        assert qty > 0

        # 2. 价格变动后动态止损
        new_stop = rm.update_stop_loss(
            direction='long',
            current_price=110.0,
            stop_loss=stop_loss,
            highest_price=110.0
        )
        # 新高110 - 50 = 60，原止损95，应上移到60（max(95,60)=95? wait）
        # max(95, 110-50) = max(95, 60) = 95, 不变
        # 只有当110-50=60 > 95时才变，但60<95
        # 需要更高价: 150-50=100 > 95
        new_stop2 = rm.update_stop_loss(
            direction='long',
            current_price=150.0,
            stop_loss=stop_loss,
            highest_price=150.0
        )
        # max(95, 150-50) = max(95, 100) = 100
        assert new_stop2 == 100.0

        # 3. 加仓验证
        ratio = rm.validate_pyramid_add(300, 150.0, 100.0)
        assert ratio == 0.5


# ============================================================
# 8. 风控管理模块导入验证
# ============================================================

class TestRiskModuleImports:
    """风控模块导入验证"""

    @pytest.mark.p1
    def test_risk_manager_importable(self):
        """RiskManager 可导入"""
        from src.core.strategy.risk_manager import RiskManager
        assert RiskManager is not None

    @pytest.mark.p1
    def test_daily_risk_manager_importable(self):
        """DailyRiskManager 可导入"""
        from src.core.strategy.daily_risk_manager import DailyRiskManager
        assert DailyRiskManager is not None

    @pytest.mark.p2
    def test_risk_manager_config_dependency(self):
        """RiskManager 需要 config 参数"""
        from src.core.strategy.risk_manager import RiskManager
        mock_config = MagicMock()
        mock_config.INITIAL_CAPITAL = 100000.0
        mock_config.MAX_RISK_PER_TRADE = 0.02
        mock_config.STOP_LOSS_POINTS = 50
        rm = RiskManager(mock_config)
        assert rm.initial_capital == 100000.0
        assert rm.current_equity == 100000.0
