#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: tests/run_all_tests.py
"""
测试运行入口
运行所有测试用例，生成测试报告
"""

import sys
import os
import unittest
import time
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))


def run_unit_tests():
    """运行单元测试"""
    print("\n" + "=" * 60)
    print("运行单元测试...")
    print("=" * 60)
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    test_modules = []
    
    try:
        from tests.test_signals import TestTopReversalDay
        suite.addTests(loader.loadTestsFromTestCase(TestTopReversalDay))
        test_modules.append("test_signals")
    except ImportError as e:
        print(f"⚠️ 无法加载 test_signals: {e}")
    
    try:
        from tests.test_symbol_manager import TestSymbolManager
        suite.addTests(loader.loadTestsFromTestCase(TestSymbolManager))
        test_modules.append("test_symbol_manager")
    except ImportError as e:
        print(f"⚠️ 无法加载 test_symbol_manager: {e}")
    
    if suite.countTestCases() == 0:
        print("❌ 没有找到任何测试用例")
        return None
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


def run_standalone_tests():
    """运行独立测试函数"""
    print("\n" + "=" * 60)
    print("运行独立测试函数...")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    test_functions = []
    
    try:
        from tests.test_signals import test_top_reversal_day
        test_functions.append(("test_top_reversal_day", test_top_reversal_day))
    except ImportError as e:
        print(f"⚠️ 无法加载 test_top_reversal_day: {e}")
    
    try:
        from tests.test_symbol_manager import test_symbol_manager
        test_functions.append(("test_symbol_manager", test_symbol_manager))
    except ImportError as e:
        print(f"⚠️ 无法加载 test_symbol_manager: {e}")
    
    if not test_functions:
        print("❌ 没有找到任何独立测试函数")
        return 0, 0
    
    for name, func in test_functions:
        try:
            print(f"\n运行: {name}")
            func()
            passed += 1
            print(f"✅ {name} 通过")
        except Exception as e:
            print(f"❌ {name} 失败: {e}")
            failed += 1
    
    return passed, failed


def generate_report(result, passed, failed, elapsed):
    """生成测试报告"""
    print("\n" + "=" * 60)
    print("测试报告")
    print("=" * 60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"总耗时: {elapsed:.2f} 秒")
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print(f"总计: {passed + failed}")
    print("=" * 60)
    
    if failed == 0 and passed > 0:
        print("🎉 所有测试通过！")
        return True
    elif failed > 0:
        print(f"⚠️ 有 {failed} 个测试失败，请检查。")
        return False
    else:
        print("⚠️ 没有运行任何测试。")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("AgiQuant 测试运行器")
    print("=" * 60)
    
    start_time = time.time()
    
    # 运行独立测试函数
    passed, failed = run_standalone_tests()
    
    # 运行单元测试
    result = run_unit_tests()
    
    elapsed = time.time() - start_time
    success = generate_report(result, passed, failed, elapsed)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()