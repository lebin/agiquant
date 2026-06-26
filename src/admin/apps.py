#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/apps.py

"""
Django 应用配置

功能说明：
1. 定义 Django 应用的元数据
2. 配置应用名称和显示名称
3. 设置默认主键字段类型

设计原则：
- 遵循 Django 应用配置规范
- 使用 BigAutoField 支持大规模数据
"""

from django.apps import AppConfig


class AdminConfig(AppConfig):
    """
    AgiQuant 管理后台应用配置

    属性：
        default_auto_field: 默认主键字段类型（BigAutoField 支持更大数据量）
        name: 应用路径（用于 Django 导入）
        verbose_name: 管理后台显示名称
    """
    default_auto_field = "django.db.models.BigAutoField"
    name = "src.admin"
    label = "agiquant"
    verbose_name = "AgiQuant 管理后台"