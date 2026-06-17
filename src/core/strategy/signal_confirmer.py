#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later


from typing import Dict, Optional
from collections import defaultdict
from datetime import datetime
from core.utils.logger import logger

class SignalConfirmer:
    """信号确认器"""
    
    def __init__(self, confirmation_bars: int = 2):
        self.confirmation_bars = confirmation_bars
        self._signal_counter = defaultdict(int)
        self._last_signal = {}
        self._last_signal_time = {}
        
    def confirm(self, signal: Dict, symbol: str) -> bool:
        """
        确认信号
        返回 True 表示信号已确认，可以执行
        """
        signal_type = signal.get('type', 'hold')
        if signal_type == 'hold':
            return False
            
        # 检查信号是否一致
        key = f"{symbol}_{signal_type}"
        current_time = datetime.now()
        
        # 获取上次信号时间
        last_time = self._last_signal_time.get(key)
        if last_time:
            # 如果信号间隔超过 30 分钟，重置计数
            if (current_time - last_time).total_seconds() > 1800:
                self._signal_counter[key] = 0
                
        self._signal_counter[key] += 1
        self._last_signal_time[key] = current_time
        self._last_signal[key] = signal
        
        if self._signal_counter[key] >= self.confirmation_bars:
            logger.info(f"信号确认: {symbol} {signal_type} (连续{self._signal_counter[key]}次)")
            self._signal_counter[key] = 0
            return True
            
        logger.debug(f"信号等待确认: {symbol} {signal_type} ({self._signal_counter[key]}/{self.confirmation_bars})")
        return False
        
    def reset(self, symbol: Optional[str] = None):
        """重置信号计数"""
        if symbol:
            for key in list(self._signal_counter.keys()):
                if key.startswith(symbol):
                    self._signal_counter[key] = 0
        else:
            self._signal_counter.clear()