#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: __init__.py
# 相对路径: src/auth/__init__.py
# 功能: 用户认证模块，提供JWT认证、用户管理和验证码
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
用户认证模块

功能：
1. 用户表定义（SQLAlchemy ORM）
2. 用户认证（密码验证）
3. 用户CRUD操作
4. 验证码生成和验证
"""

from .models import User
from .service import AuthService
from .captcha import captcha_generator

__all__ = ["User", "AuthService", "captcha_generator"]
