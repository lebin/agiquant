#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_performance_tests.py

"""
运行所有性能测试

用法:
    python test/run_performance_tests.py
    python test/run_performance_tests.py --verbose
    python test/run_performance_tests.py --coverage
"""

import sys
import subprocess
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    parser = argparse.ArgumentParser(description="运行性能测试")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument("--coverage", action="store_true", help="生成覆盖率报告")
    parser.add_argument("--failfast", "-x", action="store_true", help="首次失败即停止")
    parser.add_argument("--pdb", action="store_true", help="失败时进入调试模式")

    args = parser.parse_args()

    cmd = ["pytest", "test/performance/", "-m", "performance", "--durations=5"]

    if args.verbose:
        cmd.append("-v")
    if args.failfast:
        cmd.append("--maxfail=1")
    if args.pdb:
        cmd.append("--pdb")
    if args.coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])

    print("=" * 60)
    print("  运行性能测试")
    print("=" * 60)
    print(f"  命令: {' '.join(cmd)}")
    print("=" * 60)

    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))

    if result.returncode == 0:
        print("\n✅ 所有性能测试通过")
    else:
        print("\n❌ 部分性能测试失败")

    sys.exit(result.returncode)


if __name__ == "__main__":
    main()