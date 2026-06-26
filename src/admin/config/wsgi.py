#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/config/wsgi.py

"""
Django WSGI 入口

功能说明：
1. Django 应用的 WSGI 入口点
2. 用于生产环境部署（Gunicorn/uWSGI）

设计原则：
- 设置 Django 配置模块
- 创建 WSGI 应用实例
"""

import os
from django.core.wsgi import get_wsgi_application

# 设置 Django 配置模块
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# 创建 WSGI 应用
application = get_wsgi_application()