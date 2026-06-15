#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
回测示例 - 使用 simple_strategy 进行回测
"""

import pandas as pd
from examples.simple_strategy import double_bottom_strategy
from core.backtest.vectorbt_runner import VectorBTRunner

def run_backtest_example():
    """运行回测示例"""
    # 加载数据
    df = pd.DataFrame()  # 实际需从数据源加载
    
    # 回测
    runner = VectorBTRunner()
    result = runner.run_backtest(df, 'rb2401.SHFE', double_bottom_strategy)
    
    print(f"总收益率: {result.get('total_return', 0):.2f}%")
    print(f"夏普比率: {result.get('sharpe_ratio', 0):.2f}")
    print(f"最大回撤: {result.get('max_drawdown', 0):.2f}%")
    print(f"胜率: {result.get('win_rate', 0):.2f}%")
    
    return result

if __name__ == "__main__":
    run_backtest_example()