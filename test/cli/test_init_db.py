#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/cli/test_init_db.py

"""
数据库初始化脚本测试

测试内容：
1. 脚本执行成功
2. 表创建成功
3. 重复执行不报错
"""

import os
import sys
import tempfile
import subprocess
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_init_db_script():
    """测试数据库初始化脚本"""
    print("\n" + "=" * 50)
    print("  测试 init_db.py 脚本")
    print("=" * 50)

    # 使用临时数据库文件
    temp_db = tempfile.mktemp(suffix='.db')
    os.environ["DATABASE_URL"] = f"sqlite:///{temp_db}"

    init_db_path = PROJECT_ROOT / "sh" / "init_db.py"

    # 1. 检查脚本是否存在
    assert init_db_path.exists(), "init_db.py 不存在"
    print("✅ init_db.py 文件存在")

    # 2. 执行脚本
    result = subprocess.run(
        [sys.executable, str(init_db_path)],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT)
    )

    print(f"   脚本输出: {result.stdout}")
    if result.stderr:
        print(f"   错误输出: {result.stderr}")

    assert result.returncode == 0, f"脚本执行失败: {result.stderr}"
    print("✅ 脚本执行成功")

    # 3. 验证数据库文件存在
    assert os.path.exists(temp_db), "数据库文件未创建"
    print("✅ 数据库文件已创建")

    # 4. 验证表已创建
    import sqlite3
    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()

    expected_tables = ['orders', 'trades', 'positions', 'daily_equity', 'funding_accounts']
    for table in expected_tables:
        assert table in tables, f"表 {table} 未创建"
    print(f"✅ 所有表已创建 ({len(expected_tables)} 张表)")

    # 5. 测试重复执行
    result2 = subprocess.run(
        [sys.executable, str(init_db_path)],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT)
    )
    assert result2.returncode == 0, "重复执行失败"
    print("✅ 重复执行成功（表已存在）")

    # 清理
    os.remove(temp_db)
    print("✅ 清理完成")

    print("\n" + "=" * 50)
    print("  ✅ 所有 init_db.py 测试通过")
    print("=" * 50)


if __name__ == "__main__":
    test_init_db_script()