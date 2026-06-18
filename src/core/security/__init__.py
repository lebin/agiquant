#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/security/__init__.py
"""
安全模块 - 加密与密钥管理
"""

from .encryption import EncryptionManager, encryption_manager

__all__ = ['EncryptionManager', 'encryption_manager']