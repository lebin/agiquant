#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/base_strategy.py

"""
策略基类 - 所有策略插件必须继承此类

设计原则：
- 无第三方依赖，可安全导入
- 所有策略必须实现 on_bar() 方法
- 策略元信息（STRATEGY_ID, STRATEGY_NAME 等）由子类覆盖
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from src.core.models.signal import TradingSignal, SignalAction, SignalType
from src.core.backtest.bar_generator import Bar


class BaseStrategy(ABC):
    """策略基类 - 所有策略必须继承此类"""

    # ===== 策略元信息（子类必须覆盖） =====
    STRATEGY_ID: str = "base_strategy"
    STRATEGY_NAME: str = "基础策略"
    STRATEGY_VERSION: str = "1.0.0"
    STRATEGY_AUTHOR: str = ""

    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化策略

        Args:
            config: 策略配置参数
        """
        self.config = config or {}
        self.params = self.get_default_params()
        self._initialized = False

    def get_default_params(self) -> Dict[str, Any]:
        """获取默认参数（子类可覆盖）"""
        return {}

    def init(self) -> None:
        """初始化策略（子类可覆盖）"""
        self._initialized = True

    @abstractmethod
    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """
        K线事件处理 - 子类必须实现

        Args:
            bar: 当前K线数据

        Returns:
            TradingSignal 或 None
        """
        pass

    def on_order(self, order) -> None:
        """订单事件处理（子类可覆盖）"""
        pass

    def on_fill(self, fill) -> None:
        """成交事件处理（子类可覆盖）"""
        pass

    def on_position(self, position) -> None:
        """持仓事件处理（子类可覆盖）"""
        pass

    def on_param_update(self, params: Dict[str, Any]) -> None:
        """参数更新回调（子类可覆盖）"""
        self.params.update(params)

    def get_params(self) -> Dict[str, Any]:
        """获取当前策略参数"""
        return self.params.copy()

    def set_params(self, params: Dict[str, Any]) -> None:
        """设置策略参数"""
        self.params.update(params)
        self.on_param_update(params)

    def create_signal(self, symbol: str, action: SignalAction,
                      price: float, confidence: float = 0.5,
                      stop_loss: Optional[float] = None,
                      target_price: Optional[float] = None,
                      signal_type: SignalType = SignalType.UNKNOWN,
                      data: Optional[Dict] = None) -> TradingSignal:
        """创建交易信号"""
        return TradingSignal(
            symbol=symbol,
            signal_type=signal_type,
            action=action,
            price=price,
            stop_loss=stop_loss,
            target_price=target_price,
            confidence=confidence,
            strategy_id=self.STRATEGY_ID,
            data=data
        )

    def info(self) -> Dict[str, Any]:
        """获取策略信息"""
        return {
            'id': self.STRATEGY_ID,
            'name': self.STRATEGY_NAME,
            'version': self.STRATEGY_VERSION,
            'author': self.STRATEGY_AUTHOR,
            'initialized': self._initialized,
            'params': self.params
        }