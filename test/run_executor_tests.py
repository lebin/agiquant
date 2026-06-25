#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_executor_tests.py

#!/usr/bin/env python3
"""
运行所有交易执行器测试
"""

import sys
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

EXECUTOR_TESTS = [
    'test_tqsdk_executor.py',
    'test_ctp_executor.py',
    'test_executor_factory.py',
    'test_all_executors.py'
]

def main():
    print("=" * 60)
    print("  运行所有交易执行器测试")
    print("=" * 60)

    test_dir = PROJECT_ROOT / 'test' / 'unit' / 'executors'

    for test_file in EXECUTOR_TESTS:
        test_path = test_dir / test_file
        if not test_path.exists():
            print(f"⚠️  {test_file} 不存在，跳过")
            continue

        print(f"\n运行: {test_file}")
        result = subprocess.run(
            [sys.executable, '-m', 'pytest', str(test_path), '-v'],
            cwd=str(PROJECT_ROOT)
        )
        if result.returncode != 0:
            print(f"❌ {test_file} 失败")

    print("\n" + "=" * 60)
    print("  所有执行器测试完成")
    print("=" * 60)


if __name__ == "__main__":
    main()