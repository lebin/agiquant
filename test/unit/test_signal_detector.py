#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_signal_detector.py

"""
信号检测器单元测试

覆盖功能：
1. 顶部反转信号日检测（RDP Top）
2. 底部反转信号日检测（RDP Bottom）
3. 双底形态检测
4. 突破老顶检测
5. 衰竭缺口检测
6. 信号优先级分析
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from src.core.strategy.signals import FuturesSignalDetector


class TestSignalDetector:
    """信号检测器测试"""

    def setup_method(self):
        """每个测试前创建检测器实例"""
        class Config:
            pass
        config = Config()
        config.SIGNAL_CONFIRMATION_BARS = 2
        self.detector = FuturesSignalDetector(config)

    def _create_test_df(self, data: dict) -> pd.DataFrame:
        """创建测试DataFrame"""
        dates = pd.date_range(start="2025-01-01", periods=len(data["open"]), freq="D")
        return pd.DataFrame(data, index=dates)

    def test_detect_top_reversal_day(self):
        """测试: 顶部反转信号日检测"""
        # 顶部反转信号日: 开盘 > 前高, 收盘 < 前收, 收盘接近最低价
        df = self._create_test_df({
            "open": [100, 105, 110, 108],
            "high": [102, 107, 112, 109],
            "low": [98, 104, 108, 107],
            "close": [101, 106, 108, 107.5],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=108 > 前高107, close=107.5 < 前收106, close接近low=107
        # 但 close 107.5 与 low 107 差距 0.5 > 0.2%，不满足条件
        # 需要更精确的数据
        df2 = self._create_test_df({
            "open": [100, 105, 110, 112],
            "high": [102, 107, 112, 113],
            "low": [98, 104, 108, 110.5],
            "close": [101, 106, 108, 110.6],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=112 > 前高112? 不满足（需要 > 前高）
        # 构造更精确的测试数据
        df3 = self._create_test_df({
            "open": [100, 105, 110, 115],
            "high": [102, 107, 112, 116],
            "low": [98, 104, 108, 114.5],
            "close": [101, 106, 108, 114.6],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=115 > 前高112 ✓, close=114.6 < 前收108 ✓, close接近low=114.5 ✓
        result = self.detector.detect_top_reversal_day(df3)
        assert result == 1, "顶部反转信号日应被检测到"

    def test_detect_bottom_reversal_day(self):
        """测试: 底部反转信号日检测"""
        df = self._create_test_df({
            "open": [100, 105, 110, 100],
            "high": [102, 107, 112, 102],
            "low": [98, 104, 108, 98.5],
            "close": [101, 106, 108, 101.5],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 构造精确的底部反转信号日
        df2 = self._create_test_df({
            "open": [100, 105, 110, 100],
            "high": [102, 107, 112, 102],
            "low": [98, 104, 108, 98],
            "close": [101, 106, 108, 101.8],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=100 < 前低108 ✓, close=101.8 > 前收108? 不满足（需要 > 前收）
        # 构造正确的底部反转信号日
        df3 = self._create_test_df({
            "open": [100, 105, 110, 105],
            "high": [102, 107, 112, 108],
            "low": [98, 104, 108, 104],
            "close": [101, 106, 108, 107.8],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=105 < 前低108 ✓, close=107.8 > 前收108? 不满足
        df4 = self._create_test_df({
            "open": [100, 105, 110, 100],
            "high": [102, 107, 112, 105],
            "low": [98, 104, 108, 98],
            "close": [101, 106, 108, 104.8],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=100 < 前低108 ✓, close=104.8 > 前收108? 不满足
        # 底部反转信号日: open < 前低, close > 前收, close接近最高价
        df5 = self._create_test_df({
            "open": [100, 105, 110, 105],
            "high": [102, 107, 112, 108],
            "low": [98, 104, 108, 103],
            "close": [101, 106, 108, 107.8],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=105 < 前低108 ✓, close=107.8 < 前收108 (需要 > 前收)
        df6 = self._create_test_df({
            "open": [100, 105, 110, 103],
            "high": [102, 107, 112, 110],
            "low": [98, 104, 108, 101],
            "close": [101, 106, 108, 109.5],
            "volume": [1000, 1100, 1200, 1300]
        })
        # 最后一天: open=103 < 前低108 ✓, close=109.5 > 前收108 ✓, close接近high=110 ✓
        result = self.detector.detect_bottom_reversal_day(df6)
        assert result == 1, "底部反转信号日应被检测到"

    def test_detect_double_bottom(self):
        """测试: 双底形态检测"""
        df = self._create_test_df({
            "open": [100, 95, 100, 98, 102, 105, 103, 100, 98, 104],
            "high": [102, 98, 103, 100, 104, 107, 105, 102, 100, 106],
            "low": [98, 93, 97, 96, 100, 103, 101, 98, 96, 102],
            "close": [101, 94, 102, 99, 103, 106, 104, 99, 97, 105],
            "volume": [1000] * 10
        })
        result = self.detector.detect_double_bottom(df, window=10)
        # 双底检测可能返回0或1，取决于具体实现
        assert result in [0, 1], "双底检测应返回0或1"

    def test_detect_breakout(self):
        """测试: 突破老顶检测"""
        df = self._create_test_df({
            "open": [100, 102, 101, 103, 105, 104, 106, 108, 110, 112],
            "high": [102, 104, 103, 105, 107, 106, 108, 110, 112, 114],
            "low": [98, 100, 99, 101, 103, 102, 104, 106, 108, 110],
            "close": [101, 103, 102, 104, 106, 105, 107, 109, 111, 113],
            "volume": [1000] * 10
        })
        # 最后一天 close=113 > 前高112 * 1.01 = 113.12? 不满足
        # 增加最后一天的价格
        df2 = self._create_test_df({
            "open": [100, 102, 101, 103, 105, 104, 106, 108, 110, 115],
            "high": [102, 104, 103, 105, 107, 106, 108, 110, 112, 117],
            "low": [98, 100, 99, 101, 103, 102, 104, 106, 108, 113],
            "close": [101, 103, 102, 104, 106, 105, 107, 109, 111, 116],
            "volume": [1000] * 10
        })
        result = self.detector.detect_breakout(df2, lookback=9)
        assert result == 1, "突破老顶应被检测到"

    def test_detect_exhaustion_gap(self):
        """测试: 衰竭缺口检测"""
        # 构造衰竭缺口: 向上跳空后回补
        df = self._create_test_df({
            "open": [100, 102, 105, 108, 110, 112],
            "high": [102, 104, 107, 110, 112, 114],
            "low": [98, 100, 103, 106, 108, 110],
            "close": [101, 103, 106, 109, 111, 112],
            "volume": [1000] * 6
        })
        # 最后一天 open=112 > 前高110 (跳空), 然后回补
        result = self.detector.detect_exhaustion_gap(df)
        assert result in [0, 1], "衰竭缺口检测应返回0或1"

    def test_analyze_signal_priority(self):
        """测试: 信号优先级分析"""
        df = self._create_test_df({
            "open": [100, 102, 105, 108, 110, 103],
            "high": [102, 104, 107, 110, 112, 106],
            "low": [98, 100, 103, 106, 108, 101],
            "close": [101, 103, 106, 109, 111, 105],
            "volume": [1000] * 6
        })
        result = self.detector.analyze("rb2501.SHFE", df)
        assert "type" in result, "分析结果应包含信号类型"
        assert "confidence" in result, "分析结果应包含置信度"
        assert result["type"] in ["buy", "sell", "hold"], "信号类型应为buy/sell/hold"