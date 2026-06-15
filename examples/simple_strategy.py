#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
简单策略示例 - 双底策略
"""

import pandas as pd
from typing import Dict

def double_bottom_strategy(df: pd.DataFrame, params: Dict = None) -> Dict:
    """
    双底策略
    params:
        - window: 回溯窗口
        - threshold: 底部高度阈值
    """
    window = params.get('window', 20) if params else 20
    threshold = params.get('threshold', 0.98) if params else 0.98
    
    # 初始化信号
    buy_signals = pd.Series(0, index=df.index)
    sell_signals = pd.Series(0, index=df.index)
    
    # 寻找双底
    for i in range(window, len(df)):
        # 获取最近 window 根 K 线
        recent = df.iloc[i-window:i]
        # 找出两个最低点
        lows = recent['low'].values
        if len(lows) < 2:
            continue
        
        # 找出最低点和次低点
        sorted_lows = sorted(lows)
        if len(sorted_lows) >= 2:
            first_low = sorted_lows[0]
            second_low = sorted_lows[1]
            
            # 判断是否为双底
            if second_low > first_low * threshold:
                # 确认突破颈线
                if df['close'].iloc[i] > recent['high'].max():
                    buy_signals.iloc[i] = 1
    
    return {
        'buy': buy_signals,
        'sell': sell_signals
    }