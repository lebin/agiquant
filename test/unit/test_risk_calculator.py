#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_risk_calculator.py

"""
风险指标计算器单元测试

覆盖功能：
1. VaR计算（历史模拟法/参数法）
2. CVaR计算
3. 索提诺比率
4. 卡玛比率
5. 盈亏分布统计
"""

import pytest
import pandas as pd
import numpy as np
from src.core.analysis.risk_metrics import RiskMetricsCalculator


class TestRiskMetrics:
    """风险指标测试"""

    def test_var_historical(self):
        """测试: VaR历史模拟法"""
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0, 0.01, 1000))
        var = RiskMetricsCalculator.calculate_var(returns, 0.95, 'historical')
        assert var < 0, "VaR应为负值"
        assert -0.02 < var < 0, "VaR应在合理范围"

    def test_var_parametric(self):
        """测试: VaR参数法"""
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0.0001, 0.01, 1000))
        var = RiskMetricsCalculator.calculate_var(returns, 0.95, 'parametric')
        assert var < 0, "VaR应为负值"

    def test_cvar(self):
        """测试: CVaR"""
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0, 0.01, 1000))
        cvar = RiskMetricsCalculator.calculate_cvar(returns, 0.95)
        assert cvar < 0, "CVaR应为负值"
        assert cvar <= 0, "CVaR应不超过0"

    def test_sortino_ratio(self):
        """测试: 索提诺比率"""
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0.001, 0.01, 1000))
        sortino = RiskMetricsCalculator.calculate_sortino_ratio(returns)
        assert sortino >= 0, "索提诺比率应>=0"

    def test_calmar_ratio(self):
        """测试: 卡玛比率"""
        # 使用固定 seed 确保结果可重现
        np.random.seed(42)
        returns = pd.Series(np.random.normal(0.001, 0.01, 1000))
        max_drawdown = -0.10
        calmar = RiskMetricsCalculator.calculate_calmar_ratio(returns, max_drawdown)
        assert isinstance(calmar, (int, float)), "卡玛比率应为数值"
        assert calmar >= 0, "卡玛比率应>=0"