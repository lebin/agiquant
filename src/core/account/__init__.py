#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/account/__init__.py

"""
账户管理模块

功能：
1. 资金账号的增删改查
2. 账户密码加密存储
3. 账户状态管理

设计原则：
- 不依赖任何第三方数据源 SDK
- 使用 EncryptionManager 加密敏感信息
"""

from .account_manager import AccountManager

__all__ = ['AccountManager']