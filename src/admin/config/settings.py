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
4. 包含《AgiQuant 前端功能与业务流程说明书》中所有功能菜单和操作按钮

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

# 项目根目录: src/admin/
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

# ★ Django 根 URLconf 指向 src/admin/config/urls.py
ROOT_URLCONF = "src.admin.config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # ★ src/admin/templates/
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

# ★ WSGI 入口指向 src/admin/config/wsgi.py
WSGI_APPLICATION = "src.admin.config.wsgi.application"

# ============================================================
# 数据库（与 FastAPI 共用）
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
# ★ 静态文件配置
# ============================================================

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "static"

# 注意：STATICFILES_DIRS 用于开发环境额外的静态文件目录
# 由于静态文件已经在 src/admin/static/ 下，不需要额外配置
# 如果需要从其他地方加载静态文件，可以添加：
# STATICFILES_DIRS = [
#     BASE_DIR / "static",
# ]

# ============================================================
# FastAPI 配置（供自定义视图调用）
# ============================================================

FASTAPI_BASE_URL = os.getenv("FASTAPI_BASE_URL", "http://localhost:8000/api/v1")

# ============================================================
# ★ SimpleUI 品牌与 LOGO 配置
# ============================================================

# 站点标题（显示在浏览器标签栏）
SIMPLEUI_HOME_TITLE = "AgiQuant 量化交易系统"

# 首页标题（显示在首页页面）
SIMPLEUI_HOME_TEXT = "AgiQuant 量化交易管理后台"

# ★ LOGO 配置（根据您的实际目录结构）
# 静态文件目录: src/admin/static/
# 访问路径: /static/xxx
# 因此 LOGO 路径为: /static/img/logo.png

# 侧边栏 LOGO（推荐尺寸: 200x50）
SIMPLEUI_LOGO = "/admin/static/img/logo.svg"

# 登录页 LOGO（推荐尺寸: 200x80）
SIMPLEUI_LOGIN_LOGO = "/admin/static/img/logo.svg"

# ★ 品牌名称（如果不想用图片 LOGO，可以只显示文字）
# 如果 LOGO 图片加载失败，会显示此文字
SIMPLEUI_INDEX = "AgiQuant"

# 关闭 SimpleUI 的统计和首页信息
SIMPLEUI_HOME_INFO = False
SIMPLEUI_ANALYSIS = False
SIMPLEUI_HOME_QUICK = True

# 菜单图标（Font Awesome 5 有效图标）
# 参考：https://fontawesome.com/v5/search
SIMPLEUI_ICON = {
    "仪表盘": "fas fa-tachometer-alt",
    "行情中心": "fas fa-chart-line",
    "K线图": "fas fa-chart-bar",
    "策略管理": "fas fa-robot",
    "策略实例": "fas fa-list",
    "策略工坊": "fas fa-pencil-alt",
    "策略导出": "fas fa-file-export",
    "回测分析": "fas fa-chart-bar",
    "参数优化": "fas fa-sliders-h",
    "归因分析": "fas fa-pie-chart",
    "投资组合": "fas fa-briefcase",
    "订单管理": "fas fa-shopping-cart",
    "交易记录": "fas fa-receipt",
    "账户管理": "fas fa-wallet",
    "风险控制": "fas fa-shield-alt",
    "熔断管理": "fas fa-exclamation-triangle",
    "报告中心": "fas fa-file-alt",
    "配置中心": "fas fa-cog",
    "数据源管理": "fas fa-plug",
    "因子库管理": "fas fa-database",
    "消息中心": "fas fa-bell",
    "审计日志": "fas fa-history",
    "用户管理": "fas fa-users",
    "角色管理": "fas fa-user-tag",
}

# ★ 完整菜单配置（包含所有功能菜单）
SIMPLEUI_CONFIG = {
    "system_keep": False,
    "menu_display": [
        "仪表盘",
        "行情中心",
        "策略管理",
        "回测分析",
        "投资组合",
        "交易管理",
        "风险控制",
        "报告中心",
        "系统配置",
        "系统管理",
        "监控审计",
    ],
    "menus": [
        # ============================================================
        # 1. 仪表盘
        # ============================================================
        {
            "name": "仪表盘",
            "icon": "fas fa-tachometer-alt",
            "models": [
                {
                    "name": "仪表盘",
                    "icon": "fas fa-tachometer-alt",
                    "url": "/admin/dashboard/"
                }
            ]
        },
        # ============================================================
        # 2. 行情中心
        # ============================================================
        {
            "name": "行情中心",
            "icon": "fas fa-chart-line",
            "models": [
                {
                    "name": "行情中心",
                    "icon": "fas fa-table",
                    "url": "/admin/market/"
                },
                {
                    "name": "K线图",
                    "icon": "fas fa-chart-bar",
                    "url": "/admin/kline/"
                }
            ]
        },
        # ============================================================
        # 3. 策略管理
        # ============================================================
        {
            "name": "策略管理",
            "icon": "fas fa-robot",
            "models": [
                {
                    "name": "策略管理",
                    "icon": "fas fa-robot",
                    "url": "/admin/strategy/"
                },
                {
                    "name": "策略实例",
                    "icon": "fas fa-list",
                    "url": "/admin/agiquant/strategyinstance/"
                },
                {
                    "name": "策略工坊",
                    "icon": "fas fa-pencil-alt",
                    "url": "/admin/studio/"
                },
                {
                    "name": "策略导出",
                    "icon": "fas fa-file-export",
                    "url": "/admin/export/"
                }
            ]
        },
        # ============================================================
        # 4. 回测分析
        # ============================================================
        {
            "name": "回测分析",
            "icon": "fas fa-chart-bar",
            "models": [
                {
                    "name": "回测分析",
                    "icon": "fas fa-chart-bar",
                    "url": "/admin/backtest/"
                },
                {
                    "name": "参数优化",
                    "icon": "fas fa-sliders-h",
                    "url": "/admin/optimizer/"
                },
                {
                    "name": "归因分析",
                    "icon": "fas fa-pie-chart",
                    "url": "/admin/attribution/"
                }
            ]
        },
        # ============================================================
        # 5. 投资组合
        # ============================================================
        {
            "name": "投资组合",
            "icon": "fas fa-briefcase",
            "models": [
                {
                    "name": "投资组合",
                    "icon": "fas fa-briefcase",
                    "url": "/admin/portfolio/"
                }
            ]
        },
        # ============================================================
        # 6. 交易管理
        # ============================================================
        {
            "name": "交易管理",
            "icon": "fas fa-coins",
            "models": [
                {
                    "name": "订单管理",
                    "icon": "fas fa-shopping-cart",
                    "url": "/admin/agiquant/order/"
                },
                {
                    "name": "交易记录",
                    "icon": "fas fa-receipt",
                    "url": "/admin/agiquant/trade/"
                },
                {
                    "name": "账户管理",
                    "icon": "fas fa-wallet",
                    "url": "/admin/agiquant/fundingaccount/"
                }
            ]
        },
        # ============================================================
        # 7. 风险控制
        # ============================================================
        {
            "name": "风险控制",
            "icon": "fas fa-shield-alt",
            "models": [
                {
                    "name": "风险控制",
                    "icon": "fas fa-shield-alt",
                    "url": "/admin/risk/"
                },
                {
                    "name": "熔断管理",
                    "icon": "fas fa-exclamation-triangle",
                    "url": "/admin/circuit-breaker/"
                },
                {
                    "name": "风控规则",
                    "icon": "fas fa-list",
                    "url": "/admin/agiquant/riskrule/"
                }
            ]
        },
        # ============================================================
        # 8. 报告中心
        # ============================================================
        {
            "name": "报告中心",
            "icon": "fas fa-file-alt",
            "models": [
                {
                    "name": "报告中心",
                    "icon": "fas fa-file-alt",
                    "url": "/admin/report/"
                }
            ]
        },
        # ============================================================
        # 9. 系统配置
        # ============================================================
        {
            "name": "系统配置",
            "icon": "fas fa-cog",
            "models": [
                {
                    "name": "配置中心",
                    "icon": "fas fa-cog",
                    "url": "/admin/config/"
                },
                {
                    "name": "数据源管理",
                    "icon": "fas fa-plug",
                    "url": "/admin/datasource/"
                },
                {
                    "name": "因子库管理",
                    "icon": "fas fa-database",
                    "url": "/admin/factors/"
                },
                {
                    "name": "第三方配置",
                    "icon": "fas fa-plug",
                    "url": "/admin/agiquant/thirdpartyconfig/"
                }
            ]
        },
        # ============================================================
        # 10. 系统管理
        # ============================================================
        {
            "name": "系统管理",
            "icon": "fas fa-cogs",
            "models": [
                {
                    "name": "用户管理",
                    "icon": "fas fa-users",
                    "url": "/admin/auth/user/"
                },
                {
                    "name": "角色管理",
                    "icon": "fas fa-user-tag",
                    "url": "/admin/auth/group/"
                },
                {
                    "name": "消息中心",
                    "icon": "fas fa-bell",
                    "url": "/admin/agiquant/notification/"
                }
            ]
        },
        # ============================================================
        # 11. 监控审计
        # ============================================================
        {
            "name": "监控审计",
            "icon": "fas fa-eye",
            "models": [
                {
                    "name": "每日权益",
                    "icon": "fas fa-chart-line",
                    "url": "/admin/agiquant/dailyequity/"
                },
                {
                    "name": "持仓快照",
                    "icon": "fas fa-boxes",
                    "url": "/admin/agiquant/position/"
                },
                {
                    "name": "审计日志",
                    "icon": "fas fa-history",
                    "url": "/admin/agiquant/auditlog/"
                }
            ]
        }
    ]
}