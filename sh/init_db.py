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
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))


def main():
    """初始化数据库"""
    print("=" * 50)
    print("AgiQuant 数据库初始化")
    print("=" * 50)

    try:
        # ★ 只导入数据库管理器（不依赖任何第三方包）
        # 注意：不导入任何业务模块（如 data_source、strategy、execution 等）
        from src.core.storage.database import db_manager

        print("正在创建数据库表...")
        db_manager.create_tables()
        print("✅ 数据库初始化完成")

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保已安装依赖: pip install -r requirements.txt")
        sys.exit(1)

    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()