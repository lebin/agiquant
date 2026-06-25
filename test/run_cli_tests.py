#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_cli_tests.py

"""
运行所有 CLI 测试

用法:
    python test/run_cli_tests.py
    python test/run_cli_tests.py --verbose
"""

import sys
import subprocess
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    parser = argparse.ArgumentParser(description="运行 CLI 测试")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()

    print("=" * 60)
    print("  运行 CLI 测试")
    print("=" * 60)

    cli_dir = PROJECT_ROOT / "test" / "cli"
    scripts = [
        "test_agiquant.sh",
        "test_web.sh",
        "test_manage.sh",
        "test_verify.sh",
        "test_backup.sh",
        "test_full_workflow.sh",
        "test_cleanup.sh",
        "test_init_db.py",
    ]

    exit_code = 0

    for script in scripts:
        script_path = cli_dir / script
        if not script_path.exists():
            print(f"⚠️  {script} 不存在，跳过")
            continue

        print(f"\n执行: {script}")
        if script.endswith(".py"):
            cmd = [sys.executable, str(script_path)]
        else:
            cmd = ["bash", str(script_path)]

        if args.verbose:
            cmd.append("--verbose")

        result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
        if result.returncode != 0:
            print(f"❌ {script} 失败")
            exit_code = result.returncode
        else:
            print(f"✅ {script} 通过")

    if exit_code == 0:
        print("\n✅ 所有 CLI 测试通过")
    else:
        print("\n❌ 部分 CLI 测试失败")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()