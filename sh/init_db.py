#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/init_db.py

"""
数据库初始化脚本
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.storage.database import db_manager


def main():
    print("正在初始化数据库...")
    db_manager.create_tables()
    print("✅ 数据库初始化完成")


if __name__ == "__main__":
    main()