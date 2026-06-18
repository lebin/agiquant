#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/run_all_tests.py

"""
测试运行入口 - 运行所有测试用例
"""

import sys
import time
import unittest
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))


def run_standalone_tests():
    """运行独立测试函数"""
    print("\n" + "=" * 60)
    print("运行独立测试函数...")
    print("=" * 60)

    passed = 0
    failed = 0

    try:
        from test.test_signals import test_top_reversal_day
        print("\n运行: test_top_reversal_day")
        test_top_reversal_day()
        passed += 1
        print("✅ test_top_reversal_day 通过")
    except Exception as e:
        print(f"❌ test_top_reversal_day 失败: {e}")
        failed += 1

    try:
        from test.test_symbol_manager import test_symbol_manager
        print("\n运行: test_symbol_manager")
        test_symbol_manager()
        passed += 1
        print("✅ test_symbol_manager 通过")
    except Exception as e:
        print(f"❌ test_symbol_manager 失败: {e}")
        failed += 1

    try:
        from test.test_plugin_loader import test_plugin_loader
        print("\n运行: test_plugin_loader")
        test_plugin_loader()
        passed += 1
        print("✅ test_plugin_loader 通过")
    except Exception as e:
        print(f"❌ test_plugin_loader 失败: {e}")
        failed += 1

    return passed, failed


def run_unittest_tests():
    """运行 unittest 测试用例"""
    print("\n" + "=" * 60)
    print("运行 unittest 测试用例...")
    print("=" * 60)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    try:
        from test.test_signals import TestTopReversalDay
        suite.addTests(loader.loadTestsFromTestCase(TestTopReversalDay))
    except ImportError:
        pass

    try:
        from test.test_symbol_manager import TestSymbolManager
        suite.addTests(loader.loadTestsFromTestCase(TestSymbolManager))
    except ImportError:
        pass

    try:
        from test.test_plugin_loader import TestPluginLoader
        suite.addTests(loader.loadTestsFromTestCase(TestPluginLoader))
    except ImportError:
        pass

    if suite.countTestCases() == 0:
        print("⚠️ 没有找到 unittest 测试用例")
        return None

    runner = unittest.TextTestRunner(verbosity=2)
    return runner.run(suite)


def main():
    """主函数"""
    print("=" * 60)
    print("AgiQuant 测试运行器")
    print("=" * 60)
    print(f"Python: {sys.version}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    start_time = time.time()

    passed, failed = run_standalone_tests()
    result = run_unittest_tests()

    elapsed = time.time() - start_time

    print("\n" + "=" * 60)
    print("测试报告")
    print("=" * 60)
    print(f"总耗时: {elapsed:.2f} 秒")
    print(f"独立测试: 通过 {passed} 个，失败 {failed} 个")
    if result:
        print(f"Unittest: 运行 {result.testsRun} 个")
    print("=" * 60)

    if failed == 0 and (result is None or len(result.failures) == 0):
        print("🎉 所有测试通过！")
        sys.exit(0)
    else:
        print("⚠️ 有测试失败，请检查。")
        sys.exit(1)


if __name__ == "__main__":
    main()