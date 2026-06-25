#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/signal_confirmer.py

"""
信号确认器

功能：
1. 确认信号是否有效（连续多次出现）
2. 防止信号频繁触发
3. 信号计数管理
4. AI信号确认（可选）

设计原则：
- 信号需要连续确认多次才生效
- 超过30分钟未出现相同信号则重置计数
"""

import pandas as pd
from typing import Dict, Optional
from collections import defaultdict
from datetime import datetime
from src.core.utils.logger import logger


class SignalConfirmer:
    """信号确认器"""

    def __init__(self, confirmation_bars: int = 2):
        """
        初始化信号确认器

        Args:
            confirmation_bars: 需要连续确认的K线数量
        """
        self.confirmation_bars = confirmation_bars
        self._signal_counter = defaultdict(int)
        self._last_signal = {}
        self._last_signal_time = {}
        self._kronos_predictor = None

    def set_kronos_predictor(self, predictor):
        """设置Kronos预测器（用于AI确认）"""
        self._kronos_predictor = predictor

    def confirm(self, signal: Dict, symbol: str) -> bool:
        """
        确认信号，返回 True 表示信号已确认

        Args:
            signal: 信号字典 {'type': 'buy'/'sell'/'hold', ...}
            symbol: 品种代码

        Returns:
            True: 信号已确认
            False: 信号未确认
        """
        signal_type = signal.get('type', 'hold')
        if signal_type == 'hold':
            return False

        key = f"{symbol}_{signal_type}"
        current_time = datetime.now()

        # 如果超过30分钟未出现相同信号，重置计数
        last_time = self._last_signal_time.get(key)
        if last_time and (current_time - last_time).total_seconds() > 1800:
            self._signal_counter[key] = 0

        self._signal_counter[key] += 1
        self._last_signal_time[key] = current_time
        self._last_signal[key] = signal

        if self._signal_counter[key] >= self.confirmation_bars:
            logger.debug(f"信号确认: {symbol} {signal_type} (连续{self._signal_counter[key]}次)")
            self._signal_counter[key] = 0
            return True

        logger.debug(f"信号等待确认: {symbol} {signal_type} ({self._signal_counter[key]}/{self.confirmation_bars})")
        return False

    def confirm_with_ai(self, signal: Dict, df: pd.DataFrame) -> bool:
        """使用AI模型确认信号"""
        if not self._kronos_predictor:
            return True

        try:
            result = self._kronos_predictor.predict_signal(df)
            if result.get('signal') == 'hold':
                return False

            if signal.get('type') == result.get('signal'):
                return True

            logger.debug(f"AI信号方向不一致: {signal.get('type')} vs {result.get('signal')}")
            return False
        except Exception as e:
            logger.error(f"AI确认失败: {e}")
            return True

    def reset(self, symbol: Optional[str] = None):
        """
        重置信号计数

        Args:
            symbol: 品种代码，如果为 None 则重置所有
        """
        if symbol:
            for key in list(self._signal_counter.keys()):
                if key.startswith(symbol):
                    self._signal_counter[key] = 0
        else:
            self._signal_counter.clear()