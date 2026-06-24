#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/sandbox/__init__.py

"""
沙箱模块

功能：
1. Docker容器沙箱（策略隔离执行）
2. 资源配额限制（CPU/内存）
3. 网络隔离
4. 执行超时控制

设计原则：
- 自定义策略在隔离环境中执行
- 不影响主进程稳定性
- 资源可控，防止DoS攻击
"""

from .docker_sandbox import DockerSandbox

__all__ = ['DockerSandbox']