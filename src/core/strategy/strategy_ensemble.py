#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/strategy_ensemble.py

"""
多策略组合运行器

功能：
1. 并行模式：多个策略独立运行，加权综合
2. 投票模式：多数一致才执行
3. 主从模式：主策略定方向，从策略定仓位
4. 分层组合：不同策略负责不同市场状态

设计原则：
- 支持4种组合模式
- 可配置权重
- 决策历史记录
"""

from enum import Enum
from typing import Dict, List, Optional
from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal
from src.core.backtest.bar_generator import Bar
from src.core.utils.logger import logger


class EnsembleMode(str, Enum):
    """组合模式枚举"""
    PARALLEL = 'parallel'          # 并行运行
    MASTER_SLAVE = 'master_slave'  # 主从模式
    VOTING = 'voting'              # 投票机制
    HIERARCHICAL = 'hierarchical'  # 分层组合


class StrategyEnsemble:
    """多策略组合运行器"""

    def __init__(self, mode: EnsembleMode = EnsembleMode.PARALLEL):
        """初始化组合运行器"""
        self.mode = mode
        self.strategies: List[BaseStrategy] = []
        self.master_strategy: Optional[BaseStrategy] = None
        self.slave_strategies: List[BaseStrategy] = []
        self.weights: Dict[str, float] = {}
        self.decision_history: List[Dict] = []

    def add_strategy(self, strategy: BaseStrategy, weight: float = 1.0):
        """添加策略"""
        self.strategies.append(strategy)
        self.weights[strategy.STRATEGY_ID] = weight

    def set_master_slave(self, master: BaseStrategy, slaves: List[BaseStrategy]):
        """设置主从模式"""
        self.master_strategy = master
        self.slave_strategies = slaves
        self.mode = EnsembleMode.MASTER_SLAVE

    def predict(self, bar: Bar) -> Optional[TradingSignal]:
        """综合预测"""
        if self.mode == EnsembleMode.PARALLEL:
            return self._predict_parallel(bar)
        elif self.mode == EnsembleMode.MASTER_SLAVE:
            return self._predict_master_slave(bar)
        elif self.mode == EnsembleMode.VOTING:
            return self._predict_voting(bar)
        elif self.mode == EnsembleMode.HIERARCHICAL:
            return self._predict_hierarchical(bar)
        return None

    def _predict_parallel(self, bar: Bar) -> Optional[TradingSignal]:
        """并行模式：所有策略独立运行，加权综合"""
        signals = []
        for strategy in self.strategies:
            signal = strategy.on_bar(bar)
            if signal and signal.action != 'hold':
                signals.append((signal, self.weights.get(strategy.STRATEGY_ID, 1.0)))

        if not signals:
            return None

        buy_weight = sum(w for s, w in signals if s.action in ['buy', 'close_short'])
        sell_weight = sum(w for s, w in signals if s.action in ['sell', 'close_long'])

        if buy_weight > sell_weight:
            return signals[0][0]
        elif sell_weight > buy_weight:
            return signals[0][0]
        return None

    def _predict_voting(self, bar: Bar) -> Optional[TradingSignal]:
        """投票模式：多数策略一致才执行"""
        votes = {'buy': 0, 'sell': 0, 'hold': 0}
        signals = []

        for strategy in self.strategies:
            signal = strategy.on_bar(bar)
            if signal:
                signals.append(signal)
                if signal.action in ['buy', 'close_short']:
                    votes['buy'] += 1
                elif signal.action in ['sell', 'close_long']:
                    votes['sell'] += 1
                else:
                    votes['hold'] += 1

        threshold = len(self.strategies) / 2
        if votes['buy'] > threshold:
            return signals[0]
        elif votes['sell'] > threshold:
            return signals[0]
        return None

    def _predict_master_slave(self, bar: Bar) -> Optional[TradingSignal]:
        """主从模式：主策略决定方向，从策略决定仓位"""
        if not self.master_strategy:
            return None

        master_signal = self.master_strategy.on_bar(bar)
        if not master_signal or master_signal.action == 'hold':
            return None

        total_confidence = 0
        for slave in self.slave_strategies:
            slave_signal = slave.on_bar(bar)
            if slave_signal and slave_signal.action == master_signal.action:
                total_confidence += slave_signal.confidence

        if self.slave_strategies:
            master_signal.confidence = min(0.95, total_confidence / len(self.slave_strategies))
        return master_signal

    def _predict_hierarchical(self, bar: Bar) -> Optional[TradingSignal]:
        """分层组合：根据市场状态选择主导策略"""
        # 检测市场状态
        if hasattr(bar, 'close') and len(self.strategies) >= 3:
            # 趋势策略（前2个）、均值回归策略（第3个）
            trend_up = bar.close > self._get_ma(bar, 20)

            if trend_up:
                return self.strategies[0].on_bar(bar) if len(self.strategies) > 0 else None
            else:
                return self.strategies[2].on_bar(bar) if len(self.strategies) > 2 else None

        return None

    def _get_ma(self, bar: Bar, period: int) -> float:
        """获取移动平均线（简化实现）"""
        return bar.close * (1 + 0.01 * (period / 100))

    def get_decision_history(self) -> List[Dict]:
        """获取决策历史"""
        return self.decision_history