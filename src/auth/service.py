#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# 文件名: service.py
# 相对路径: src/auth/service.py
# 功能: 用户认证服务，提供密码哈希、用户验证、CRUD操作、RBAC权限
# 开源协议: AGPL-3.0
# 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# 创建日期: 2026-06-27

"""
用户认证服务

功能：
1. 密码哈希（PBKDF2）
2. 密码验证
3. 用户认证
4. 用户CRUD操作
5. RBAC权限控制
"""

import hashlib
import secrets
from datetime import datetime
from typing import Optional, Tuple, List
from sqlalchemy import text
from src.core.storage.database import db_manager
from src.core.utils.logger import logger
from .models import User, Role


class AuthService:
    """用户认证服务"""

    def __init__(self):
        self._ensure_user_table()

    def _ensure_user_table(self):
        """确保用户表存在"""
        try:
            db_manager.execute(text("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username VARCHAR(150) UNIQUE NOT NULL,
                    email VARCHAR(254),
                    password_hash VARCHAR(128) NOT NULL,
                    role VARCHAR(20) DEFAULT 'viewer',
                    is_active BOOLEAN DEFAULT 1,
                    is_staff BOOLEAN DEFAULT 0,
                    is_superuser BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP
                )
            """))
            # 添加role列（如果不存在）
            try:
                db_manager.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'viewer'"))
            except Exception:
                pass  # 列已存在
            self._seed_default_admin()
        except Exception as e:
            logger.warning(f"初始化用户表失败: {e}")

    def _seed_default_admin(self):
        """创建默认管理员账号"""
        try:
            result = db_manager.fetch_one(text("SELECT COUNT(*) as cnt FROM users"))
            if result and result['cnt'] == 0:
                self.create_user("admin", "admin123", "admin@agiquant.com",
                               role=Role.SUPERADMIN, is_superuser=True)
                logger.info("已创建默认管理员: admin/admin123")
        except Exception as e:
            logger.debug(f"检查用户表失败: {e}")

    @staticmethod
    def _hash_password(password: str) -> str:
        """密码哈希（PBKDF2）"""
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}:{pwd_hash.hex()}"

    @staticmethod
    def _verify_password(password: str, password_hash: str) -> bool:
        """验证密码"""
        try:
            salt, hash_hex = password_hash.split(':')
            pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return pwd_hash.hex() == hash_hex
        except Exception:
            return False

    def authenticate(self, username: str, password: str) -> Optional[User]:
        """验证用户凭证"""
        try:
            row = db_manager.fetch_one(text(
                "SELECT * FROM users WHERE username = :username AND is_active = 1"
            ), {"username": username})

            if not row:
                return None

            if not self._verify_password(password, row['password_hash']):
                return None

            db_manager.execute(text(
                "UPDATE users SET last_login = :now WHERE id = :id"
            ), {"now": datetime.utcnow(), "id": row['id']})

            return self._row_to_user(row)

        except Exception as e:
            logger.error(f"用户认证失败: {e}")
            return None

    def get_user(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        try:
            row = db_manager.fetch_one(text(
                "SELECT * FROM users WHERE id = :id"
            ), {"id": user_id})
            return self._row_to_user(row) if row else None
        except Exception:
            return None

    def get_user_by_username(self, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        try:
            row = db_manager.fetch_one(text(
                "SELECT * FROM users WHERE username = :username"
            ), {"username": username})
            return self._row_to_user(row) if row else None
        except Exception:
            return None

    def create_user(self, username: str, password: str, email: str = "",
                    role: str = Role.VIEWER, is_staff: bool = False,
                    is_superuser: bool = False) -> User:
        """创建用户"""
        password_hash = self._hash_password(password)
        now = datetime.utcnow()

        db_manager.execute(text("""
            INSERT INTO users (username, email, password_hash, role, is_staff, is_superuser, created_at, updated_at)
            VALUES (:username, :email, :password_hash, :role, :is_staff, :is_superuser, :created_at, :updated_at)
        """), {
            "username": username,
            "email": email,
            "password_hash": password_hash,
            "role": role,
            "is_staff": is_staff,
            "is_superuser": is_superuser,
            "created_at": now,
            "updated_at": now,
        })

        return self.get_user_by_username(username)

    def update_user_role(self, user_id: int, role: str) -> bool:
        """更新用户角色"""
        if role not in Role.ALL_ROLES:
            return False
        try:
            db_manager.execute(text(
                "UPDATE users SET role = :role, updated_at = :now WHERE id = :id"
            ), {"role": role, "now": datetime.utcnow(), "id": user_id})
            return True
        except Exception:
            return False

    def update_password(self, user_id: int, new_password: str) -> bool:
        """更新用户密码"""
        try:
            password_hash = self._hash_password(new_password)
            db_manager.execute(text(
                "UPDATE users SET password_hash = :hash, updated_at = :now WHERE id = :id"
            ), {"hash": password_hash, "now": datetime.utcnow(), "id": user_id})
            return True
        except Exception:
            return False

    def list_users(self, page: int = 1, page_size: int = 20) -> Tuple[list, int]:
        """获取用户列表"""
        try:
            count_result = db_manager.fetch_one(text("SELECT COUNT(*) as total FROM users"))
            total = count_result['total'] if count_result else 0

            offset = (page - 1) * page_size
            rows = db_manager.fetch_all(text(
                "SELECT * FROM users ORDER BY id LIMIT :limit OFFSET :offset"
            ), {"limit": page_size, "offset": offset})

            items = [self._row_to_user(row).to_dict() for row in rows]
            return items, total
        except Exception:
            return [], 0

    def check_permission(self, user_id: int, permission: str) -> bool:
        """检查用户是否有指定权限"""
        user = self.get_user(user_id)
        if user is None:
            return False
        return user.has_permission(permission)

    @staticmethod
    def _row_to_user(row) -> User:
        """将数据库行转换为User对象"""
        user = User()
        user.id = row['id']
        user.username = row['username']
        user.email = row.get('email')
        user.password_hash = row['password_hash']
        user.role = row.get('role', Role.VIEWER)
        user.is_active = row.get('is_active', True)
        user.is_staff = row.get('is_staff', False)
        user.is_superuser = row.get('is_superuser', False)
        user.created_at = row.get('created_at')
        user.updated_at = row.get('updated_at')
        user.last_login = row.get('last_login')
        return user


# 全局单例
auth_service = AuthService()
