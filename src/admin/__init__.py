#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/__init__.py

"""
Django Admin 管理后台模块

功能说明：
1. 作为 Django 应用的入口
2. 指定默认应用配置
3. 导出核心组件

设计原则：
- 保持 __init__.py 简洁，仅做包声明和配置
- 所有业务逻辑在子模块中实现
"""

# ============================================================
# 默认应用配置
# ============================================================

default_app_config = "src.admin.apps.AdminConfig"

# ============================================================
# 导出核心组件（供外部引用）
# ============================================================

# 当其他模块 from src.admin import * 时，导出以下组件
__all__ = []