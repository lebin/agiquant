#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_complete_tests.py

#!/usr/bin/env python3
"""
完整测试运行脚本

运行所有测试（API + 单元 + 集成 + 性能 + 安全）
用法: python test/run_complete_tests.py
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def run_command(cmd, cwd=None):
    """运行命令并返回结果"""
    print(f"\n执行: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd or str(PROJECT_ROOT))
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="AgiQuant 完整测试运行")
    parser.add_argument("--api", action="store_true", help="运行API测试")
    parser.add_argument("--unit", action="store_true", help="运行单元测试")
    parser.add_argument("--integration", action="store_true", help="运行集成测试")
    parser.add_argument("--performance", action="store_true", help="运行性能测试")
    parser.add_argument("--security", action="store_true", help="运行安全测试")
    parser.add_argument("--cli", action="store_true", help="运行CLI测试")
    parser.add_argument("--all", action="store_true", help="运行所有测试")
    parser.add_argument("--coverage", action="store_true", help="生成覆盖率报告")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()

    # 默认运行所有
    if not any([args.api, args.unit, args.integration, args.performance,
                args.security, args.cli, args.all]):
        args.all = True

    exit_code = 0

    # 安装测试依赖
    print_header("安装测试依赖")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "test/requirements-test.txt"])

    pytest_cmd = ["pytest"]

    if args.verbose:
        pytest_cmd.append("-v")

    if args.coverage:
        pytest_cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])

    # 运行API测试
    if args.api or args.all:
        print_header("运行API接口测试")
        cmd = pytest_cmd + ["test/api/", "-m", "api"]
        ret = run_command(cmd)
        if ret != 0:
            exit_code = ret

    # 运行单元测试
    if args.unit or args.all:
        print_header("运行单元测试")
        cmd = pytest_cmd + ["test/unit/", "-m", "unit"]
        ret = run_command(cmd)
        if ret != 0:
            exit_code = ret

    # 运行集成测试
    if args.integration or args.all:
        print_header("运行集成测试")
        cmd = pytest_cmd + ["test/integration/", "-m", "integration"]
        ret = run_command(cmd)
        if ret != 0:
            exit_code = ret

    # 运行性能测试
    if args.performance or args.all:
        print_header("运行性能测试")
        cmd = pytest_cmd + ["test/performance/", "-m", "performance", "--durations=10"]
        ret = run_command(cmd)
        if ret != 0:
            exit_code = ret

    # 运行安全测试
    if args.security or args.all:
        print_header("运行安全测试")
        cmd = pytest_cmd + ["test/security/", "-m", "security"]
        ret = run_command(cmd)
        if ret != 0:
            exit_code = ret

    # 运行CLI测试
    if args.cli or args.all:
        print_header("运行CLI测试")
        print("\n⚠️ CLI测试需要手动执行shell脚本:")
        print("  bash test/cli/test_agiquant.sh")
        print("  bash test/cli/test_web.sh")
        print("  bash test/cli/test_manage.sh")
        print("  bash test/cli/test_verify.sh")
        print("  python test/cli/test_init_db.py")

    # 输出结果
    print_header("测试结果汇总")
    if exit_code == 0:
        print("✅ 所有测试通过")
    else:
        print("❌ 部分测试失败")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()