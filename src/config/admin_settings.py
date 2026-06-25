#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/config/admin_settings.py

"""
Admin 配置
"""

import os
from pydantic_settings import BaseSettings


class AdminSettings(BaseSettings):
    """Admin 配置类"""

    # Admin 数据库（可与主库共用）
    DATABASE_URL: str = os.getenv("ADMIN_DATABASE_URL", "sqlite:///data/admin.db")

    # Admin 密钥
    SECRET_KEY: str = os.getenv("ADMIN_SECRET_KEY", "admin-secret-key-change-in-production")

    # 认证配置
    AUTH_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ADMIN_TOKEN_EXPIRE_MINUTES", "60"))
    AUTH_REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("ADMIN_REFRESH_TOKEN_EXPIRE_DAYS", "7"))

    # 验证码配置
    CAPTCHA_EXPIRE_SECONDS: int = int(os.getenv("ADMIN_CAPTCHA_EXPIRE_SECONDS", "300"))
    CAPTCHA_LENGTH: int = int(os.getenv("ADMIN_CAPTCHA_LENGTH", "4"))

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# 创建全局单例
admin_settings = AdminSettings()