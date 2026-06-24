#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: sh/init_db.py

"""
数据库初始化脚本

设计原则（核心）：
1. 仅创建数据库表，不依赖任何业务模块
2. 不加载第三方数据源或交易接口
3. 纯净的 ORM 建表操作
4. 不需要任何第三方 SDK（如 tqsdk、gm、ctp 等）

使用方法：
    python sh/init_db.py

执行流程：
1. 导入配置（settings）
2. 导入数据库管理器（db_manager）
3. 调用 create_tables() 创建所有表
4. 如果表已存在，跳过创建（不报错）
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    """初始化数据库"""
    print("=" * 60)
    print("  AgiQuant 数据库初始化工具")
    print("=" * 60)
    print(f"  项目根目录: {PROJECT_ROOT}")
    print(f"  数据库URL: {os.getenv('DATABASE_URL', 'sqlite:///data/trading.db (默认)')}")
    print("=" * 60)
    print()

    try:
        # ★ 只导入数据库管理器（不依赖任何第三方包）
        # 注意：不导入任何业务模块（如 data_source、strategy、execution 等）
        from src.core.storage.database import db_manager

        print("📦 正在创建数据库表...")

        # 调用 create_tables()，内部使用 CREATE TABLE IF NOT EXISTS
        db_manager.create_tables()

        print("✅ 数据库初始化完成！")

        # 打印表列表（验证）
        print()
        print("📋 已创建的表:")
        from sqlalchemy import inspect
        with db_manager.get_session() as session:
            inspector = inspect(session.bind)
            tables = inspector.get_table_names()
            for table in sorted(tables):
                print(f"   - {table}")
            print()
            print(f"   共 {len(tables)} 张表")

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print()
        print("请确保已安装依赖:")
        print("  pip install -r requirements.txt")
        sys.exit(1)

    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        print()
        print("可能原因:")
        print("  1. 数据库文件被占用")
        print("  2. 数据库连接配置错误")
        print("  3. 磁盘空间不足")
        sys.exit(1)


if __name__ == "__main__":
    main()