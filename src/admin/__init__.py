#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/__init__.py

"""
Admin 管理后台模块

职责：
1. 用户管理（CRUD）
2. 角色管理（CRUD + 权限分配）
3. 权限管理（查看权限列表）
4. 验证码生成与校验
5. 自定义页面（仪表盘/K线图/策略工坊）
"""

from .site import admin_site
from .auth import generate_captcha, verify_captcha

__all__ = [
    'admin_site',
    'generate_captcha',
    'verify_captcha',
]