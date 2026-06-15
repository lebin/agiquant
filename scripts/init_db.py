#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

# 数据库初始化脚本
from core.storage.database import Database

if __name__ == "__main__":
    db = Database()
    db._init_db()
    print("✅ 数据库初始化完成")
