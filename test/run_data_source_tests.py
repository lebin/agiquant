#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_data_source_tests.py

#!/usr/bin/env python3
"""
运行所有数据源测试
"""

import sys
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 数据源测试列表
DATA_SOURCE_TESTS = [
    'test_simulated_adapter.py',
    'test_tqsdk_adapter.py',
    'test_xtquant_adapter.py',
    'test_ctp_adapter.py',
    'test_myquant_adapter.py',
    'test_tushare_adapter.py',
    'test_akshare_adapter.py',
    'test_factory.py',
    'test_data_source_registry.py'
]

def main():
    print("=" * 60)
    print("  运行所有数据源适配器测试")
    print("=" * 60)

    test_dir = PROJECT_ROOT / 'test' / 'unit' / 'data_sources'

    for test_file in DATA_SOURCE_TESTS:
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
    print("  所有数据源测试完成")
    print("=" * 60)


if __name__ == "__main__":
    main()