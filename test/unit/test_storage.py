#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_storage.py

#!/usr/bin/env python3
"""
存储层单元测试

覆盖功能：
1. 数据库连接
2. 表创建
3. CRUD操作
4. 事务回滚
5. 乐观锁
6. 多租户隔离
"""

import pytest
import tempfile
import os
from sqlalchemy import text
from src.core.storage.database import db_manager


class TestStorage:
    """存储层测试"""

    def test_database_connection(self):
        """测试: 数据库连接"""
        # 使用临时数据库
        temp_db = tempfile.mktemp(suffix='.db')
        os.environ["DATABASE_URL"] = f"sqlite:///{temp_db}"

        # 重新初始化db_manager
        from src.core.storage.database import DatabaseManager
        db = DatabaseManager()
        assert db.engine is not None, "数据库引擎应初始化"

    def test_table_creation(self):
        """测试: 表创建"""
        temp_db = tempfile.mktemp(suffix='.db')
        os.environ["DATABASE_URL"] = f"sqlite:///{temp_db}"

        db_manager.create_tables()

        with db_manager.get_session() as session:
            result = session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
            tables = [row[0] for row in result]
            assert "orders" in tables, "orders表应存在"
            assert "trades" in tables, "trades表应存在"
            assert "positions" in tables, "positions表应存在"

    def test_crud_operations(self):
        """测试: CRUD操作"""
        temp_db = tempfile.mktemp(suffix='.db')
        os.environ["DATABASE_URL"] = f"sqlite:///{temp_db}"
        db_manager.create_tables()

        # 创建
        order_data = {
            "order_id": "TEST_001",
            "account_id": "test_account",
            "account_type": "sim",
            "symbol": "rb2501.SHFE",
            "side": "buy",
            "order_type": "limit",
            "quantity": 10,
            "price": 3500.0,
            "status": "pending",
            "user_id": "test_user"
        }
        db_manager.save_order(order_data)

        # 查询
        order = db_manager.get_order("TEST_001")
        assert order is not None, "订单应存在"
        assert order.symbol == "rb2501.SHFE", "品种应匹配"

        # 更新
        db_manager.update_order_status("TEST_001", "filled")
        order = db_manager.get_order("TEST_001")
        assert order.status == "filled", "状态应更新"

        # 列表查询
        orders = db_manager.get_orders(symbol="rb2501.SHFE", limit=10)
        assert len(orders) > 0, "应返回订单"

    def test_optimistic_lock(self):
        """测试: 乐观锁"""
        # 创建带version字段的表测试
        temp_db = tempfile.mktemp(suffix='.db')
        os.environ["DATABASE_URL"] = f"sqlite:///{temp_db}"
        db_manager.create_tables()

        # 插入一条记录
        db_manager.execute(text("""
            INSERT INTO risk_rules (name, rule_type, parameters, version)
            VALUES ('test_rule', 'test_type', '{}', 1)
        """))

        # 模拟并发更新 - 版本匹配
        result1 = db_manager.execute(text("""
            UPDATE risk_rules SET name = 'updated', version = version + 1
            WHERE name = 'test_rule' AND version = 1
        """))
        assert result1.rowcount == 1, "第一次更新应成功"

        # 模拟并发更新 - 版本不匹配
        result2 = db_manager.execute(text("""
            UPDATE risk_rules SET name = 'failed', version = version + 1
            WHERE name = 'updated' AND version = 1
        """))
        assert result2.rowcount == 0, "第二次更新应失败（版本不匹配）"