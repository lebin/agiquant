#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/config/settings.py

"""
Django Admin 配置

功能说明：
1. 所有 Django Admin 的配置项
2. 与 FastAPI 共用数据库
3. 集成 django-simpleui 主题

配置项分类：
    - 基础配置：SECRET_KEY, DEBUG, ALLOWED_HOSTS
    - 应用配置：INSTALLED_APPS, MIDDLEWARE
    - 数据库配置：与 FastAPI 共用 trading.db
    - 静态文件配置：STATIC_URL, STATIC_ROOT
    - SimpleUI 配置：主题、菜单、图标
"""

import os
from pathlib import Path

# ============================================================
# 基础配置
# ============================================================

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 安全配置（生产环境必须修改）
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "django-secret-key-change-in-production")
DEBUG = os.getenv("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = ["*"]

# ============================================================
# 应用配置
# ============================================================

INSTALLED_APPS = [
    "simpleui",  # ★ SimpleUI 必须在 admin 之前
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "src.admin",  # ★ 注册 admin 模块
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "src.admin.config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # ★ 统一模板目录
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "src.admin.config.wsgi.application"

# ============================================================
# 数据库配置（与 FastAPI 共用）
# ============================================================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR.parent.parent / "data" / "trading.db",
    }
}

# ============================================================
# 密码验证
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ============================================================
# 国际化
# ============================================================

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

# ============================================================
# 静态文件
# ============================================================

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "static"
STATICFILES_DIRS = [BASE_DIR / "static" / "agiquant"]

# ============================================================
# FastAPI 配置（供自定义视图调用）
# ============================================================

FASTAPI_BASE_URL = os.getenv("FASTAPI_BASE_URL", "http://localhost:8000/api/v1")

# ============================================================
# SimpleUI 配置
# ============================================================

# 关闭 SimpleUI 的统计和首页信息
SIMPLEUI_HOME_INFO = False
SIMPLEUI_ANALYSIS = False
SIMPLEUI_HOME_QUICK = True

# 菜单图标
SIMPLEUI_ICON = {
    "用户管理": "fas fa-users",
    "策略实例": "fas fa-list",
    "订单管理": "fas fa-shopping-cart",
    "交易记录": "fas fa-receipt",
    "每日权益": "fas fa-chart-line",
    "持仓快照": "fas fa-boxes",
    "资金账户": "fas fa-wallet",
    "回测任务": "fas fa-chart-bar",
    "风控规则": "fas fa-shield-alt",
    "第三方配置": "fas fa-cog",
    "通知消息": "fas fa-bell",
    "审计日志": "fas fa-history",
}

# 自定义菜单
SIMPLEUI_CONFIG = {
    "system_keep": False,
    "menu_display": [
        "用户管理",
        "策略管理",
        "交易管理",
        "回测管理",
        "风控管理",
        "系统配置",
        "监控审计",
    ],
    "menus": [
        {
            "name": "用户管理",
            "icon": "fas fa-users",
            "models": [
                {"name": "用户", "icon": "fas fa-user", "url": "/admin/auth/user/"},
                {"name": "角色", "icon": "fas fa-user-tag", "url": "/admin/auth/group/"},
            ]
        },
        {
            "name": "策略管理",
            "icon": "fas fa-robot",
            "models": [
                {"name": "策略实例", "icon": "fas fa-list", "url": "/admin/src/admin/strategyinstance/"},
            ]
        },
        {
            "name": "交易管理",
            "icon": "fas fa-coins",
            "models": [
                {"name": "订单管理", "icon": "fas fa-shopping-cart", "url": "/admin/src/admin/order/"},
                {"name": "交易记录", "icon": "fas fa-receipt", "url": "/admin/src/admin/trade/"},
                {"name": "资金账户", "icon": "fas fa-wallet", "url": "/admin/src/admin/fundingaccount/"},
            ]
        },
        {
            "name": "回测管理",
            "icon": "fas fa-chart-bar",
            "models": [
                {"name": "回测任务", "icon": "fas fa-tasks", "url": "/admin/src/admin/backtesttask/"},
            ]
        },
        {
            "name": "风控管理",
            "icon": "fas fa-shield-alt",
            "models": [
                {"name": "风控规则", "icon": "fas fa-list", "url": "/admin/src/admin/riskrule/"},
            ]
        },
        {
            "name": "系统配置",
            "icon": "fas fa-cog",
            "models": [
                {"name": "第三方配置", "icon": "fas fa-plug", "url": "/admin/src/admin/thirdpartyconfig/"},
            ]
        },
        {
            "name": "监控审计",
            "icon": "fas fa-eye",
            "models": [
                {"name": "每日权益", "icon": "fas fa-chart-line", "url": "/admin/src/admin/dailyequity/"},
                {"name": "持仓快照", "icon": "fas fa-boxes", "url": "/admin/src/admin/position/"},
                {"name": "通知消息", "icon": "fas fa-bell", "url": "/admin/src/admin/notification/"},
                {"name": "审计日志", "icon": "fas fa-history", "url": "/admin/src/admin/auditlog/"},
            ]
        },
    ]
}