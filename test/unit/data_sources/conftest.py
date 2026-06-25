#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/data_sources/conftest.py

#!/usr/bin/env python3
"""
数据源测试配置
"""

import pytest
from unittest.mock import patch, MagicMock
from src.core.data.data_source_factory import DataSourceFactory


@pytest.fixture
def data_source_factory():
    """获取数据源工厂实例"""
    return DataSourceFactory()


@pytest.fixture
def mock_imports():
    """Mock第三方导入"""
    with patch('importlib.import_module') as mock_import:
        mock_module = MagicMock()
        mock_import.return_value = mock_module
        yield mock_import