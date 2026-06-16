#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: core/storage/__init__.py
"""
持久化存储模块
"""

from .database import Database

__all__ = ['Database']