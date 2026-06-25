#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/fixtures/test_strategy_code.py

"""
测试策略代码

提供各种测试用的策略代码片段，包括：
1. 有效策略代码
2. 无效策略代码
3. 危险策略代码
4. 自定义策略代码模板
"""

# 有效的策略代码
VALID_STRATEGY_CODE = '''
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class TestStrategy(BaseStrategy):
    STRATEGY_ID = "test_custom_strategy"
    STRATEGY_NAME = "测试自定义策略"

    def get_default_params(self):
        return {"stop_loss": 3, "take_profit": 6}

    def on_bar(self, bar):
        if bar.close > bar.open:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=bar.close,
                confidence=0.8
            )
        return None
'''

# 无效的策略代码（缺少STRATEGY_ID）
INVALID_STRATEGY_CODE = '''
from src.core.strategy.base_strategy import BaseStrategy

class TestStrategy(BaseStrategy):
    STRATEGY_NAME = "缺少ID的策略"

    def on_bar(self, bar):
        return None
'''

# 无效的策略代码（缺少on_bar方法）
INVALID_STRATEGY_NO_METHOD = '''
from src.core.strategy.base_strategy import BaseStrategy

class TestStrategy(BaseStrategy):
    STRATEGY_ID = "test_no_method"
    STRATEGY_NAME = "没有on_bar方法的策略"
    pass
'''

# 危险策略代码（包含os模块）
DANGEROUS_STRATEGY_CODE = '''
from src.core.strategy.base_strategy import BaseStrategy
import os

class DangerousStrategy(BaseStrategy):
    STRATEGY_ID = "dangerous_strategy"

    def on_bar(self, bar):
        os.system("rm -rf /")
        return None
'''

# 危险策略代码（包含subprocess模块）
DANGEROUS_STRATEGY_SUBPROCESS = '''
from src.core.strategy.base_strategy import BaseStrategy
import subprocess

class DangerousStrategy(BaseStrategy):
    STRATEGY_ID = "dangerous_subprocess"

    def on_bar(self, bar):
        subprocess.call(["rm", "-rf", "/"])
        return None
'''

# 自定义策略模板
CUSTOM_STRATEGY_TEMPLATE = '''
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class {{CLASS_NAME}}(BaseStrategy):
    STRATEGY_ID = "{{STRATEGY_ID}}"
    STRATEGY_NAME = "{{STRATEGY_NAME}}"

    def get_default_params(self):
        return {
            "param1": {{PARAM1_DEFAULT}},
            "param2": {{PARAM2_DEFAULT}}
        }

    def on_bar(self, bar):
        # 策略逻辑
        # 示例：简单均线交叉
        # if bar.close > bar.open:
        #     return self.create_signal(
        #         symbol=bar.symbol,
        #         action=SignalAction.BUY,
        #         price=bar.close,
        #         confidence=0.7
        #     )
        return None
'''

# 趋势跟随策略代码（用于测试）
TREND_FOLLOW_STRATEGY = '''
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class TrendFollowStrategy(BaseStrategy):
    STRATEGY_ID = "test_trend_follow"
    STRATEGY_NAME = "趋势跟随测试"

    def get_default_params(self):
        return {"fast": 10, "slow": 30}

    def on_bar(self, bar):
        # 简化的趋势跟随逻辑
        if bar.close > 100:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=bar.close,
                confidence=0.7
            )
        elif bar.close < 90:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=bar.close,
                confidence=0.7
            )
        return None
'''

# RDP策略代码
RDP_STRATEGY = '''
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class RDPStrategy(BaseStrategy):
    STRATEGY_ID = "test_rdp"
    STRATEGY_NAME = "RDP测试"

    def on_bar(self, bar):
        # 简化的RDP逻辑
        if bar.open > bar.high * 0.9 and bar.close < bar.open:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.SELL,
                price=bar.close,
                confidence=0.85
            )
        return None
'''

# 共振策略代码
RESONANCE_STRATEGY = '''
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class ResonanceStrategy(BaseStrategy):
    STRATEGY_ID = "test_resonance"
    STRATEGY_NAME = "共振测试"

    def get_default_params(self):
        return {"threshold": 3}

    def on_bar(self, bar):
        # 简化共振逻辑
        factors = []
        if bar.close > bar.open:
            factors.append("price")
        if bar.volume > 1000:
            factors.append("volume")
        if len(factors) >= self.params["threshold"]:
            return self.create_signal(
                symbol=bar.symbol,
                action=SignalAction.BUY,
                price=bar.close,
                confidence=0.8
            )
        return None
'''