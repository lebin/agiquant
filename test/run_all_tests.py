#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_all_tests.py

"""
AgiQuant 测试运行入口

运行所有测试：
    python test/run_all_tests.py

运行特定测试：
    python test/run_all_tests.py --api           # 只运行 API 测试
    python test/run_all_tests.py --cli           # 只运行 CLI 测试
    python test/run_all_tests.py --unit          # 只运行单元测试
    python test/run_all_tests.py --integration   # 只运行集成测试
    python test/run_all_tests.py --security      # 只运行安全测试
    python test/run_all_tests.py --performance   # 只运行性能测试
    python test/run_all_tests.py --coverage      # 运行测试并生成覆盖率报告
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def run_pytest(args):
    """运行 pytest 测试"""
    cmd = ["pytest"]

    # 添加测试目录
    test_dirs = []
    if args.api:
        test_dirs.append("test/api/")
    if args.cli:
        test_dirs.append("test/cli/")
    if args.unit:
        test_dirs.append("test/unit/")
    if args.integration:
        test_dirs.append("test/integration/")
    if args.security:
        test_dirs.append("test/security/")
    if args.performance:
        test_dirs.append("test/performance/")

    # 如果指定了目录，添加对应的 marker
    if args.api:
        cmd.append("-m api")
    if args.unit:
        cmd.append("-m unit")
    if args.integration:
        cmd.append("-m integration")
    if args.security:
        cmd.append("-m security")
    if args.performance:
        cmd.append("-m performance")

    cmd.extend(test_dirs)

    if args.coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])

    if args.verbose:
        cmd.append("-v")

    if args.failfast:
        cmd.append("--maxfail=1")

    if args.no_capture:
        cmd.append("-s")

    # 运行测试
    print("=" * 60)
    print("  AgiQuant 测试运行")
    print("=" * 60)
    print(f"  命令: {' '.join(cmd)}")
    print("=" * 60)

    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))

    return result.returncode


def run_shell_tests():
    """运行 shell 脚本测试"""
    print("\n" + "=" * 60)
    print("  运行 Shell 脚本测试")
    print("=" * 60)

    test_dir = PROJECT_ROOT / "test" / "cli"

    scripts = [
        "test_agiquant.sh",
        "test_web.sh",
        "test_manage.sh",
        "test_verify.sh"
    ]

    all_passed = True
    for script in scripts:
        script_path = test_dir / script
        if not script_path.exists():
            print(f"⚠️  {script} 不存在，跳过")
            continue

        print(f"\n执行: {script}")
        result = subprocess.run(
            ["bash", str(script_path)],
            cwd=str(PROJECT_ROOT)
        )
        if result.returncode != 0:
            all_passed = False
            print(f"❌ {script} 失败")

    return 0 if all_passed else 1


def run_python_shell_tests():
    """运行 Python shell 脚本测试"""
    print("\n" + "=" * 60)
    print("  运行 Python Shell 脚本测试")
    print("=" * 60)

    test_file = PROJECT_ROOT / "test" / "cli" / "test_init_db.py"

    if not test_file.exists():
        print("⚠️  test_init_db.py 不存在，跳过")
        return 0

    result = subprocess.run(
        [sys.executable, str(test_file)],
        cwd=str(PROJECT_ROOT)
    )

    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="AgiQuant 测试运行工具")
    parser.add_argument("--api", action="store_true", help="只运行 API 测试")
    parser.add_argument("--cli", action="store_true", help="只运行 CLI 测试")
    parser.add_argument("--unit", action="store_true", help="只运行单元测试")
    parser.add_argument("--integration", action="store_true", help="只运行集成测试")
    parser.add_argument("--security", action="store_true", help="只运行安全测试")
    parser.add_argument("--performance", action="store_true", help="只运行性能测试")
    parser.add_argument("--coverage", action="store_true", help="生成覆盖率报告")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument("--failfast", "-x", action="store_true", help="首次失败即停止")
    parser.add_argument("--no-capture", "-s", action="store_true", help="不捕获输出")

    args = parser.parse_args()

    # 如果没有指定任何测试类型，运行所有
    if not any([args.api, args.cli, args.unit, args.integration, args.security, args.performance]):
        args.api = True
        args.cli = True
        args.unit = True
        args.integration = True
        args.security = True
        args.performance = True

    exit_code = 0

    if args.api or args.unit or args.integration or args.security or args.performance:
        ret = run_pytest(args)
        if ret != 0:
            exit_code = ret

    if args.cli:
        ret = run_shell_tests()
        if ret != 0:
            exit_code = ret

        ret = run_python_shell_tests()
        if ret != 0:
            exit_code = ret

    print("\n" + "=" * 60)
    if exit_code == 0:
        print("  ✅ 所有测试通过")
    else:
        print("  ❌ 部分测试失败")
    print("=" * 60)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()