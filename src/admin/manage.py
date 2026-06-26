#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/manage.py

"""
Django 管理工具入口

功能说明：
1. 设置 Django 环境变量
2. 执行 Django 管理命令（迁移、创建用户、运行服务器等）

使用方式：
    python manage.py migrate      # 执行数据库迁移
    python manage.py createsuperuser  # 创建管理员账号
    python manage.py runserver    # 启动开发服务器

设计原则：
- 作为 Django 命令行工具的入口
- 确保环境变量在命令执行前正确设置
- 提供友好的错误提示
"""

import os
import sys


def main():
    """
    主函数：执行 Django 管理命令

    流程：
    1. 设置 Django 配置模块路径
    2. 导入 Django 管理模块
    3. 执行命令行参数指定的命令
    """
    # 设置 Django 配置模块（指向 config/settings.py）
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    try:
        # 导入 Django 管理模块
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # 如果 Django 未安装，给出明确提示
        raise ImportError(
            "Django 未安装，请执行以下命令安装:\n"
            "  pip install django django-simpleui"
        ) from exc

    # 执行命令行参数
    execute_from_command_line(sys.argv)


# 确保脚本被直接运行时执行 main()
if __name__ == "__main__":
    main()