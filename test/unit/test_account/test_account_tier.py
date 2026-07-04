#!/usr/bin/env python3
"""三级账户进阶管理单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.account.account_tier_manager import AccountTierManager, AccountTier


class TestAccountTierManager:
    """三级账户进阶管理测试"""

    def setup_method(self):
        self.manager = AccountTierManager()

    def test_tier_config_l1(self):
        """测试L1等级配置"""
        config = self.manager.get_tier_config(AccountTier.BACKTEST)
        assert config.max_capital is None
        assert "backtest" in config.allowed_modes
        assert "simulation" not in config.allowed_modes

    def test_tier_config_l2(self):
        """测试L2等级配置"""
        config = self.manager.get_tier_config(AccountTier.SIMULATION)
        assert config.max_capital == 500_000
        assert "backtest" in config.allowed_modes
        assert "simulation" in config.allowed_modes
        assert "live" not in config.allowed_modes

    def test_tier_config_l3(self):
        """测试L3等级配置"""
        config = self.manager.get_tier_config(AccountTier.LIVE)
        assert config.max_capital is None
        assert "live" in config.allowed_modes

    def test_validate_trade_l1(self):
        """测试L1交易模式验证"""
        assert self.manager.validate_trade(AccountTier.BACKTEST, "backtest") is True
        assert self.manager.validate_trade(AccountTier.BACKTEST, "simulation") is False
        assert self.manager.validate_trade(AccountTier.BACKTEST, "live") is False

    def test_validate_trade_l2(self):
        """测试L2交易模式验证"""
        assert self.manager.validate_trade(AccountTier.SIMULATION, "backtest") is True
        assert self.manager.validate_trade(AccountTier.SIMULATION, "simulation") is True
        assert self.manager.validate_trade(AccountTier.SIMULATION, "live") is False

    def test_validate_trade_l3(self):
        """测试L3交易模式验证"""
        assert self.manager.validate_trade(AccountTier.LIVE, "backtest") is True
        assert self.manager.validate_trade(AccountTier.LIVE, "simulation") is True
        assert self.manager.validate_trade(AccountTier.LIVE, "live") is True

    def test_can_advance(self):
        """测试进阶检查"""
        can, next_tier = self.manager.can_advance(AccountTier.BACKTEST)
        assert can is True
        assert next_tier == AccountTier.SIMULATION

        can, next_tier = self.manager.can_advance(AccountTier.SIMULATION)
        assert can is True
        assert next_tier == AccountTier.LIVE

        can, next_tier = self.manager.can_advance(AccountTier.LIVE)
        assert can is False
        assert next_tier is None

    def test_can_downgrade(self):
        """测试降级检查"""
        can, prev_tier = self.manager.can_downgrade(AccountTier.LIVE)
        assert can is True
        assert prev_tier == AccountTier.SIMULATION

        can, prev_tier = self.manager.can_downgrade(AccountTier.BACKTEST)
        assert can is False
        assert prev_tier is None
