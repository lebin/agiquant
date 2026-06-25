#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/test_data_source_registry.py

#!/usr/bin/env python3
"""
数据源注册表测试

覆盖功能：
1. 所有数据源配置完整性
2. 数据源名称唯一性
3. 市场覆盖完整性
4. 依赖包配置
"""

import pytest
from src.api.config_status_api import DATA_SOURCES


class TestDataSourceRegistry:
    """数据源注册表测试"""

    def test_all_sources_count(self):
        """测试: 数据源数量（13个）"""
        assert len(DATA_SOURCES) >= 13, "至少有13个数据源"
        print(f"✅ 数据源数量: {len(DATA_SOURCES)}")

    def test_source_names_unique(self):
        """测试: 数据源名称唯一"""
        names = [s['name'] for s in DATA_SOURCES]
        assert len(names) == len(set(names)), "数据源名称应唯一"
        print("✅ 数据源名称唯一")

    def test_market_coverage(self):
        """测试: 市场覆盖"""
        markets = set()
        for ds in DATA_SOURCES:
            for market in ds.get('markets', []):
                markets.add(market)

        expected_markets = ['国内期货', 'A股', '股票', '期货', '基金', '指数']
        for expected in expected_markets:
            assert expected in str(markets) or any(expected in m for m in markets), \
                f"应覆盖 {expected}"
        print(f"✅ 市场覆盖: {markets}")

    def test_required_fields(self):
        """测试: 必要字段"""
        required_fields = ['name', 'description', 'markets', 'supports_history',
                          'supports_realtime', 'package', 'installed', 'priority', 'enabled', 'status']
        for ds in DATA_SOURCES:
            for field in required_fields:
                assert field in ds, f"{ds.get('name')} 缺少 {field}"
        print("✅ 所有数据源包含必要字段")