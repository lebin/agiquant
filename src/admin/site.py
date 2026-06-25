#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/site.py

"""
AdminSite 配置
"""

from fastapi_amis_admin.admin import AdminSite
from fastapi_amis_admin.admin.settings import Settings
from fastapi_amis_admin.admin.auth import Auth
from fastapi_user_auth.admin import UserAdmin, RoleAdmin, PermissionAdmin
from src.config.admin_settings import admin_settings

# 创建 AdminSite
admin_site = AdminSite(
    settings=Settings(
        database_url_async=admin_settings.DATABASE_URL,
        secret_key=admin_settings.SECRET_KEY,
    ),
    auth=Auth(
        database_url=admin_settings.DATABASE_URL,
        secret_key=admin_settings.SECRET_KEY,
    )
)

# 注册用户/角色/权限管理（FastAPI-Amis-Admin 内置）
admin_site.register_admin(UserAdmin)
admin_site.register_admin(RoleAdmin)
admin_site.register_admin(PermissionAdmin)

# 注册自定义页面
from src.admin.pages.dashboard import DashboardAdmin
from src.admin.pages.kline import KlineAdmin
from src.admin.pages.studio import StudioAdmin

admin_site.register_admin(DashboardAdmin)
admin_site.register_admin(KlineAdmin)
admin_site.register_admin(StudioAdmin)

# 注册认证路由
from src.admin.auth import router as auth_router
admin_site.router.include_router(auth_router)