#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/web/__init__.py

"""
Web 控制台模块 - 按需导出

功能：
1. Web 页面路由（Jinja2 模板）
2. 静态资源服务（CSS/JS）

设计原则：
- 使用 FastAPI 的 Jinja2Templates
- 支持响应式设计（PC/移动端）
"""

from .web_routes import router as web_router

__all__ = ['web_router']