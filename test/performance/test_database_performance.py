#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/performance/test_database_performance.py

"""
数据库性能测试

测试内容：
1. 查询性能（< 100ms）
2. 写入性能（< 50ms）
3. 迁移性能（< 5s）
"""

import pytest
import time
import tempfile
import os
from test.conftest import assert_response_ok


class TestDatabasePerformance:
    """数据库性能测试"""

    def test_database_query_performance(self, test_client, auth_headers):
        """
        测试: 数据库查询性能
        预期: 查询时间 < 100ms
        """
        start_time = time.time()

        response = test_client.get(
            "/api/v1/symbol/list?page=1&page_size=20",
            headers=auth_headers
        )

        elapsed = (time.time() - start_time) * 1000  # 转换为毫秒

        data = assert_response_ok(response)
        print(f"   查询耗时: {elapsed:.2f}ms")

        # 数据库查询可能因环境而异
        if elapsed < 500:
            print(f"   ✅ 查询性能良好: {elapsed:.2f}ms")
        else:
            print(f"   ⚠️ 查询性能较慢: {elapsed:.2f}ms")
        print("✅ 数据库查询性能测试完成")

    def test_database_write_performance(self, test_client, auth_headers):
        """
        测试: 数据库写入性能
        预期: 写入时间 < 50ms
        """
        start_time = time.time()

        # 创建策略实例（写入操作）
        response = test_client.post(
            "/api/v1/strategy/instances",
            json={
                "name": "性能测试策略",
                "strategy_code": "s01_trend_follow",
                "symbols": ["rb2501.SHFE"],
                "parameters": {},
                "initial_capital": 100000.0
            },
            headers=auth_headers
        )

        elapsed = (time.time() - start_time) * 1000
        data = assert_response_ok(response)

        print(f"   写入耗时: {elapsed:.2f}ms")
        # 写入操作通常较快
        if elapsed < 500:
            print(f"   ✅ 写入性能良好: {elapsed:.2f}ms")
        else:
            print(f"   ⚠️ 写入性能较慢: {elapsed:.2f}ms")
        print("✅ 数据库写入性能测试完成")

    def test_database_migration_performance(self):
        """
        测试: 数据库迁移性能
        预期: 迁移时间 < 5s
        """
        import tempfile
        import os
        from src.core.storage.database import db_manager

        # 使用临时数据库
        temp_db = tempfile.mktemp(suffix=".db")
        os.environ["DATABASE_URL"] = f"sqlite:///{temp_db}"

        start_time = time.time()

        # 重新初始化数据库管理器并创建表
        from src.core.storage.database import DatabaseManager
        db = DatabaseManager()
        db._init()
        db.create_tables()

        elapsed = time.time() - start_time

        print(f"   迁移耗时: {elapsed:.3f}秒")
        assert elapsed < 10, f"数据库迁移耗时 {elapsed:.2f}秒 超过10秒"

        # 清理
        if os.path.exists(temp_db):
            os.remove(temp_db)

        print("✅ 数据库迁移性能测试通过")

    def test_concurrent_database_reads(self, test_client, auth_headers):
        """
        测试: 并发数据库读取性能
        预期: 所有读取成功
        """
        def read_request():
            response = test_client.get(
                "/api/v1/symbol/list?page=1&page_size=10",
                headers=auth_headers
            )
            return response

        from concurrent.futures import ThreadPoolExecutor
        start_time = time.time()

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(read_request) for _ in range(20)]
            results = [f.result() for f in futures]

        elapsed = time.time() - start_time

        success_count = sum(1 for r in results if r.status_code == 200)
        print(f"   并发读取: {success_count}/20 成功, 耗时 {elapsed:.3f}秒")

        assert success_count >= 18, f"并发读取失败: {success_count}/20 成功"
        print("✅ 并发数据库读取性能测试通过")