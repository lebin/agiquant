#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/test_plugin_loader.py

import unittest
from pathlib import Path
from src.core.strategy.plugin_loader import PluginLoader


class TestPluginLoader(unittest.TestCase):
    """测试策略插件加载器"""

    def setUp(self):
        self.loader = PluginLoader()

    def test_load_plugins(self):
        """测试加载插件"""
        plugin_dir = Path("src/core/strategy/plugins")
        if not plugin_dir.exists():
            self.skipTest("插件目录不存在")
        plugins = self.loader.load_plugins()
        self.assertIsInstance(plugins, dict)


def test_plugin_loader():
    """独立测试函数"""
    loader = PluginLoader()
    plugin_dir = Path("src/core/strategy/plugins")
    if not plugin_dir.exists():
        print("⚠️ 插件目录不存在，跳过测试")
        return
    plugins = loader.load_plugins()
    print(f"✅ 加载了 {len(plugins)} 个策略插件")


if __name__ == "__main__":
    unittest.main()