#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
信号检测器测试
"""

import pandas as pd
from core.strategy.signals import FuturesSignalDetector

def test_top_reversal_day():
    """测试顶部反转信号日"""
    detector = FuturesSignalDetector({})
    
    # 构造测试数据
    df = pd.DataFrame({
        'open': [100, 102],
        'high': [101, 103],
        'low': [99, 100],
        'close': [100, 100.5],
        'volume': [1000, 1000]
    })
    
    # 应该检测到反转信号
    signal = detector.detect_top_reversal_day(df)
    assert signal == 1, "应该检测到顶部反转信号"
    
    print("✅ 顶部反转信号日测试通过")

if __name__ == "__main__":
    test_top_reversal_day()