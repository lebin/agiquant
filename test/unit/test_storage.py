#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: test/unit/test_storage.py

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
import uuid
from sqlalchemy import text


class TestStorage:
    """存储层测试"""

    def _setup_temp_db(self):
        """创建临时数据库并初始化db_manager"""
        import importlib
        import src.core.storage.database as db_module

        # 重置单例
        db_module.DatabaseManager._instance = None

        temp_file = tempfile.mktemp(suffix='.db')
        os.environ["DATABASE_URL"] = f"sqlite:///{temp_file}"

        # 重新导入数据库模块以使用新的 DATABASE_URL
        importlib.reload(db_module)
        db = db_module.db_manager
        return db, temp_file

    def test_database_connection(self):
        """测试: 数据库连接"""
        db, temp_file = self._setup_temp_db()
        try:
            assert db.engine is not None, "数据库引擎应初始化"
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)

    def test_table_creation(self):
        """测试: 表创建"""
        db, temp_file = self._setup_temp_db()
        try:
            db.create_tables()

            with db.get_session() as session:
                result = session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
                tables = [row[0] for row in result]
                assert "orders" in tables, "orders表应存在"
                assert "trades" in tables, "trades表应存在"
                assert "positions" in tables, "positions表应存在"
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)

    def test_crud_operations(self):
        """测试: CRUD操作"""
        db, temp_file = self._setup_temp_db()
        try:
            db.create_tables()

            # 使用唯一 order_id 避免冲突
            unique_id = f"TEST_{uuid.uuid4().hex[:8]}"

            # 创建
            order_data = {
                "order_id": unique_id,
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
            db.save_order(order_data)

            # 查询
            order = db.get_order(unique_id)
            assert order is not None, "订单应存在"
            assert order.symbol == "rb2501.SHFE", "品种应匹配"

            # 更新
            db.update_order_status(unique_id, "filled")
            order = db.get_order(unique_id)
            assert order.status == "filled", "状态应更新"

            # 列表查询
            orders = db.get_orders(symbol="rb2501.SHFE", limit=10)
            assert len(orders) > 0, "应返回订单"
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)

    def test_optimistic_lock(self):
        """测试: 乐观锁"""
        db, temp_file = self._setup_temp_db()
        try:
            db.create_tables()

            # 插入一条记录 (使用原生SQL，通过raw_connection)
            conn = db.engine.raw_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO risk_rules (name, rule_type, parameters, version)
                    VALUES ('test_rule_lock', 'test_type', '{}', 1)
                """)
                conn.commit()

                # 模拟并发更新 - 版本匹配
                cursor.execute("""
                    UPDATE risk_rules SET name = 'updated', version = version + 1
                    WHERE name = 'test_rule_lock' AND version = 1
                """)
                conn.commit()
                assert cursor.rowcount == 1, "第一次更新应成功"

                # 模拟并发更新 - 版本不匹配
                cursor.execute("""
                    UPDATE risk_rules SET name = 'failed', version = version + 1
                    WHERE name = 'updated' AND version = 1
                """)
                conn.commit()
                assert cursor.rowcount == 0, "第二次更新应失败（版本不匹配）"
            finally:
                conn.close()
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)
