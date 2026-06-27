#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: models.py
# 相对路径: src/auth/models.py
# 功能: 用户模型定义（SQLAlchemy ORM），支持RBAC权限控制
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
用户模型

使用 SQLAlchemy ORM 定义用户表，支持 RBAC 权限控制。

角色定义：
- superadmin: 超级管理员，拥有所有权限
- admin: 管理员，可管理用户和系统配置
- trader: 交易员，可执行交易和管理策略
- viewer: 观察者，只读权限

权限定义：
- user:read, user:write, user:delete
- strategy:read, strategy:write, strategy:execute
- order:read, order:write
- position:read
- risk:read, risk:write
- config:read, config:write
- report:read, report:write
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


# 角色和权限常量
class Role:
    SUPERADMIN = "superadmin"
    ADMIN = "admin"
    TRADER = "trader"
    VIEWER = "viewer"

    ALL_ROLES = [SUPERADMIN, ADMIN, TRADER, VIEWER]

    # 角色-权限映射
    PERMISSIONS = {
        SUPERADMIN: ["*"],  # 所有权限
        ADMIN: [
            "user:read", "user:write", "user:delete",
            "strategy:read", "strategy:write", "strategy:execute",
            "order:read", "order:write", "position:read",
            "risk:read", "risk:write",
            "config:read", "config:write",
            "report:read", "report:write",
        ],
        TRADER: [
            "strategy:read", "strategy:write", "strategy:execute",
            "order:read", "order:write", "position:read",
            "risk:read",
            "report:read",
        ],
        VIEWER: [
            "strategy:read", "order:read", "position:read",
            "risk:read", "report:read",
        ],
    }


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(150), unique=True, nullable=False, index=True)
    email = Column(String(254), nullable=True)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(20), default=Role.VIEWER, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_staff = Column(Boolean, default=False, nullable=False)
    is_superuser = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)

    def has_permission(self, permission: str) -> bool:
        """检查用户是否有指定权限"""
        if self.is_superuser:
            return True
        perms = Role.PERMISSIONS.get(self.role, [])
        if "*" in perms:
            return True
        return permission in perms

    def has_any_permission(self, permissions: list) -> bool:
        """检查用户是否有任一指定权限"""
        return any(self.has_permission(p) for p in permissions)

    def to_dict(self):
        """转换为字典"""
        def format_dt(dt):
            if dt is None:
                return None
            if isinstance(dt, str):
                return dt
            return dt.isoformat()

        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "is_staff": self.is_staff,
            "is_superuser": self.is_superuser,
            "permissions": Role.PERMISSIONS.get(self.role, []),
            "created_at": format_dt(self.created_at),
            "last_login": format_dt(self.last_login),
        }

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"
