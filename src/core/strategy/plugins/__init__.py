#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/strategy/plugins/__init__.py

"""
策略插件包

此目录下的所有策略插件由 PluginLoader 在系统启动时自动加载。
新增策略插件时，只需在此目录下创建新的 Python 文件即可。

可用策略：
- gann_time_cycle: 江恩时间周期策略
- gann_angles: 江恩角度线策略
- trend_follow: 趋势跟随策略

使用方式：
1. 将策略文件放入此目录
2. 重启服务，系统自动加载
3. 在 Web 控制台或 strategies.yaml 中配置策略实例
"""

# 使 plugins 成为 Python 包