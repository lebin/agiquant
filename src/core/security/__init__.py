#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/security/__init__.py

"""
安全模块 - 加密与密钥管理

功能：
1. AES-256-GCM 加密/解密
2. 主密钥管理
3. 支持字典整体加密/解密

设计原则：
- 使用 cryptography 库实现 AES-256-GCM
- 密钥从环境变量读取
- 不依赖任何第三方数据源 SDK
"""

from .encryption import EncryptionManager, encryption_manager

__all__ = ['EncryptionManager', 'encryption_manager']