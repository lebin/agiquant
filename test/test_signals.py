#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/test_signals.py

import unittest
import pandas as pd
from src.core.strategy.signals import FuturesSignalDetector


class TestTopReversalDay(unittest.TestCase):
    """测试顶部反转信号日"""

    def test_detect_top_reversal_day(self):
        detector = FuturesSignalDetector({})
        df = pd.DataFrame({
            'open': [100, 102],
            'high': [101, 103],
            'low': [99, 100],
            'close': [100, 100.5],
            'volume': [1000, 1000]
        })
        signal = detector.detect_top_reversal_day(df)
        self.assertEqual(signal, 1, "应该检测到顶部反转信号")


def test_top_reversal_day():
    """独立测试函数"""
    detector = FuturesSignalDetector({})
    df = pd.DataFrame({
        'open': [100, 102],
        'high': [101, 103],
        'low': [99, 100],
        'close': [100, 100.5],
        'volume': [1000, 1000]
    })
    signal = detector.detect_top_reversal_day(df)
    assert signal == 1, "应该检测到顶部反转信号"
    print("✅ 顶部反转信号日测试通过")


if __name__ == "__main__":
    unittest.main()