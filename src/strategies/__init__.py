#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/strategies/__init__.py

"""
策略实现包

所有策略文件统一存放在此目录下，由 PluginLoader 在系统启动时自动加载。

策略列表（共20个）：
- s01_trend_follow: 趋势跟随策略
- s02_trend_reversal: 趋势反转策略
- s03_double_bottom: 双底交易策略
- s04_breakout: 突破策略
- s05_rdp_top: 顶部反转策略
- s06_rdp_bottom: 底部反转策略
- s07_exhaustion_gap: 衰竭缺口策略
- s08_fifty_percent_retracement: 50%回调策略
- s09_volume_confirm: 成交量确认策略
- s10_gann_time_cycle: 江恩时间周期策略
- s11_gann_angles: 江恩角度线策略
- s12_single_bottom: 单底买入策略
- s13_triple_bottom: 三底买入策略
- s14_percentage_retracement: 百分比买卖策略
- s15_three_week_rule: 三星期规则策略
- s16_five_seven_point: 5/7点规则策略
- s17_new_high_low: 新高/新低追市策略
- s18_safest_entry: 最安全买卖点策略
- s19_fast_market: 快速市场价位策略
- s20_resonance: 波动法则/共振策略

使用方式：
1. 策略文件放入此目录
2. 重启服务，系统自动加载
3. 在 Web 控制台或 strategies.yaml 中配置策略实例

设计原则：
- 策略与核心框架分离，便于用户自定义扩展
- 所有策略继承自 src.core.strategy.base_strategy.BaseStrategy
- 策略文件命名规范：s{编号}_{策略名称}.py
"""

# 使 strategies 成为 Python 包