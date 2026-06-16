#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: web/__init__.py
"""
Web 控制台
"""

from .web_routes import router as web_router

__all__ = ['web_router']