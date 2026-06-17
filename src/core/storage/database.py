#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
数据库管理 - SQLite 持久化存储
"""

import sqlite3
import json
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

class Database:
    """SQLite 数据库管理器"""
    
    def __init__(self, db_path: str = "data/trading.db"):
        self.db_path = db_path
        self._init_db()
        
    def _init_db(self):
        """初始化数据库表"""
        # 确保目录存在
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            # 订单表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL,
                    account_type TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    order_type TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL,
                    stop_price REAL,
                    status TEXT NOT NULL,
                    filled_quantity REAL DEFAULT 0,
                    filled_price REAL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    order_ref TEXT,
                    strategy_id TEXT,
                    signal_type TEXT,
                    comment TEXT
                )
            """)
            
            # 交易记录表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL NOT NULL,
                    commission REAL DEFAULT 0,
                    pnl REAL DEFAULT 0,
                    strategy_id TEXT,
                    signal_type TEXT,
                    order_ref TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 持仓快照表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS positions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    qty REAL NOT NULL,
                    avg_price REAL NOT NULL,
                    current_price REAL NOT NULL,
                    unrealized_pnl REAL NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 每日权益表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_equity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    total_equity REAL NOT NULL,
                    cash REAL NOT NULL,
                    market_value REAL NOT NULL,
                    unrealized_pnl REAL NOT NULL,
                    realized_pnl REAL NOT NULL,
                    daily_return REAL DEFAULT 0,          -- 新增：日收益率
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 策略参数表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS strategy_params (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_id TEXT NOT NULL,
                    param_name TEXT NOT NULL,
                    param_value TEXT NOT NULL,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 资金账户表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS funding_accounts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    account_type TEXT NOT NULL,
                    broker TEXT NOT NULL,
                    account_number TEXT,
                    encrypted_password TEXT,
                    encrypted_trade_password TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 账户快照表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS account_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id TEXT NOT NULL,
                    snapshot_time TEXT NOT NULL,
                    total_equity REAL NOT NULL,
                    available_cash REAL NOT NULL,
                    margin_used REAL,
                    positions_json TEXT,
                    source TEXT DEFAULT 'sync',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 策略持仓对照表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS strategy_positions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    strategy_id TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    avg_price REAL NOT NULL,
                    current_price REAL,
                    status TEXT DEFAULT 'active',
                    last_sync_time TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(account_id, symbol, strategy_id)
                )
            """)
            
            # 优化运行记录表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS optimization_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT UNIQUE NOT NULL,
                    symbol TEXT NOT NULL,
                    target_metric TEXT NOT NULL,
                    param_ranges TEXT NOT NULL,
                    best_params TEXT NOT NULL,
                    best_value REAL NOT NULL,
                    n_trials INTEGER NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 优化历史明细表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS optimization_trials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    trial_number INTEGER NOT NULL,
                    params TEXT NOT NULL,
                    value REAL NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 第三方服务配置表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS third_party_config (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_type TEXT NOT NULL,
                    config_name TEXT NOT NULL,
                    config_data TEXT NOT NULL,
                    auth_type TEXT DEFAULT 'custom',     -- 新增：认证类型字段
                    is_default INTEGER DEFAULT 0,
                    is_active INTEGER DEFAULT 1,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source_type, config_name)
                )
            """)
            
            # 创建索引
            conn.execute("CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_positions_symbol ON positions(symbol);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_daily_equity_date ON daily_equity(date);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_symbol ON orders(symbol);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_account_snapshots_account ON account_snapshots(account_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_strategy_positions_account ON strategy_positions(account_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_third_party_config_source ON third_party_config(source_type);")
    
    # ==================== 订单操作 ====================
    
    def save_order(self, order_data: Dict):
        """保存订单"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO orders 
                (id, account_id, account_type, symbol, side, order_type, quantity, price,
                 stop_price, status, filled_quantity, filled_price, created_at, updated_at,
                 order_ref, strategy_id, signal_type, comment)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_data['id'],
                order_data.get('account_id', ''),
                order_data.get('account_type', 'sim'),
                order_data['symbol'],
                order_data['side'],
                order_data['order_type'],
                order_data['quantity'],
                order_data.get('price'),
                order_data.get('stop_price'),
                order_data['status'],
                order_data.get('filled_quantity', 0),
                order_data.get('filled_price', 0),
                order_data.get('created_at', datetime.now().isoformat()),
                order_data.get('updated_at', datetime.now().isoformat()),
                order_data.get('order_ref'),
                order_data.get('strategy_id'),
                order_data.get('signal_type'),
                order_data.get('comment')
            ))
    
    def update_order_status(self, order_id: str, status: str, 
                           filled_quantity: float = 0, filled_price: float = 0):
        """更新订单状态"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE orders SET status = ?, filled_quantity = ?, filled_price = ?, updated_at = ?
                WHERE id = ?
            """, (status, filled_quantity, filled_price, datetime.now().isoformat(), order_id))
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """获取订单"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return dict(row) if row else None
    
    def get_orders_by_account(self, account_id: str, limit: int = 100) -> List[Dict]:
        """获取指定账户的订单"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM orders WHERE account_id = ? 
                ORDER BY created_at DESC LIMIT ?
            """, (account_id, limit)).fetchall()
            return [dict(row) for row in rows]
    
    # ==================== 交易记录操作 ====================
    
    def save_trade(self, trade_data: Dict) -> int:
        """保存交易记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO trades 
                (timestamp, symbol, side, quantity, price, commission, pnl, 
                 strategy_id, signal_type, order_ref)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade_data.get('timestamp', datetime.now().isoformat()),
                trade_data['symbol'],
                trade_data['side'],
                trade_data['quantity'],
                trade_data['price'],
                trade_data.get('commission', 0),
                trade_data.get('pnl', 0),
                trade_data.get('strategy_id'),
                trade_data.get('signal_type'),
                trade_data.get('order_ref')
            ))
            return cursor.lastrowid
    
    def get_trades(self, symbol: str = None, start_date: str = None, 
                   end_date: str = None, limit: int = 100) -> List[Dict]:
        """查询交易记录"""
        query = "SELECT * FROM trades WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
            
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 持仓操作 ====================
    
    def save_position_snapshot(self, positions: Dict, timestamp: str = None):
        """保存持仓快照"""
        if timestamp is None:
            timestamp = datetime.now().isoformat()
            
        with sqlite3.connect(self.db_path) as conn:
            for symbol, pos in positions.items():
                conn.execute("""
                    INSERT INTO positions 
                    (timestamp, symbol, qty, avg_price, current_price, unrealized_pnl)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    timestamp,
                    symbol,
                    pos.get('qty', 0),
                    pos.get('avg_price', 0),
                    pos.get('current_price', 0),
                    pos.get('unrealized_pnl', 0)
                ))
    
    def get_latest_positions(self) -> List[Dict]:
        """获取最新持仓"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM positions
                WHERE timestamp = (SELECT MAX(timestamp) FROM positions)
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 每日权益操作 ====================
    
    def save_daily_equity(self, equity_data: Dict):
        """保存每日权益"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO daily_equity 
                (date, total_equity, cash, market_value, unrealized_pnl, realized_pnl, daily_return)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                equity_data['date'],
                equity_data['total_equity'],
                equity_data['cash'],
                equity_data['market_value'],
                equity_data['unrealized_pnl'],
                equity_data['realized_pnl'],
                equity_data.get('daily_return', 0)
            ))
    
    def get_daily_equity(self, days: int = 30) -> pd.DataFrame:
        """获取权益曲线数据"""
        with sqlite3.connect(self.db_path) as conn:
            query = """
                SELECT date, total_equity, cash, market_value, 
                       unrealized_pnl, realized_pnl
                FROM daily_equity
                ORDER BY date DESC
                LIMIT ?
            """
            df = pd.read_sql_query(query, conn, params=(days,))
            return df.sort_values('date')
    
    # ==================== 资金账户操作 ====================
    
    def save_account(self, account_data: Dict):
        """保存资金账户"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO funding_accounts
                (id, name, account_type, broker, account_number, 
                 encrypted_password, encrypted_trade_password, status,
                 updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                account_data['id'],
                account_data['name'],
                account_data['account_type'],
                account_data['broker'],
                account_data.get('account_number'),
                account_data.get('encrypted_password'),
                account_data.get('encrypted_trade_password'),
                account_data.get('status', 'active'),
                datetime.now().isoformat()
            ))
    
    def get_account(self, account_id: str) -> Optional[Dict]:
        """获取资金账户"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT * FROM funding_accounts WHERE id = ?
            """, (account_id,)).fetchone()
            return dict(row) if row else None
    
    def get_all_accounts(self, account_type: str = None) -> List[Dict]:
        """获取所有资金账户"""
        query = "SELECT * FROM funding_accounts WHERE 1=1"
        params = []
        if account_type:
            query += " AND account_type = ?"
            params.append(account_type)
        query += " ORDER BY created_at DESC"
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
    
    # ==================== 账户快照操作 ====================
    
    def save_account_snapshot(self, snapshot_data: Dict):
        """保存账户快照"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO account_snapshots
                (account_id, snapshot_time, total_equity, available_cash, 
                 margin_used, positions_json, source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                snapshot_data['account_id'],
                snapshot_data['snapshot_time'],
                snapshot_data['total_equity'],
                snapshot_data['available_cash'],
                snapshot_data.get('margin_used'),
                json.dumps(snapshot_data.get('positions_json', [])),
                snapshot_data.get('source', 'sync')
            ))
    
    def get_latest_snapshot(self, account_id: str) -> Optional[Dict]:
        """获取最新快照"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT * FROM account_snapshots 
                WHERE account_id = ? ORDER BY snapshot_time DESC LIMIT 1
            """, (account_id,)).fetchone()
            if row:
                data = dict(row)
                data['positions_json'] = json.loads(data['positions_json'])
                return data
            return None
    
    # ==================== 策略持仓操作 ====================
    
    def register_strategy_position(self, account_id: str, symbol: str, 
                                   strategy_id: str, quantity: float, 
                                   avg_price: float, current_price: float = None):
        """注册策略持仓"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO strategy_positions
                (account_id, symbol, strategy_id, quantity, avg_price, current_price, 
                 last_sync_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                account_id,
                symbol,
                strategy_id,
                quantity,
                avg_price,
                current_price,
                datetime.now().isoformat()
            ))
    
    def get_strategy_positions(self, account_id: str) -> List[Dict]:
        """获取策略持仓"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT * FROM strategy_positions 
                WHERE account_id = ? AND status = 'active'
            """, (account_id,)).fetchall()
            return [dict(row) for row in rows]
    
    # ==================== 第三方配置操作 ====================
    
    def save_third_party_config(self, source_type: str, config_name: str, 
                                config_data: str, is_default: int = 0):
        """保存第三方配置"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO third_party_config
                (source_type, config_name, config_data, is_default, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (source_type, config_name, config_data, is_default))
    
    def get_third_party_config(self, source_type: str, config_name: str) -> Optional[str]:
        """获取第三方配置"""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("""
                SELECT config_data FROM third_party_config
                WHERE source_type = ? AND config_name = ? AND is_active = 1
            """, (source_type, config_name)).fetchone()
            return row[0] if row else None
    
    def list_third_party_configs(self, source_type: str = None) -> List[Dict]:
        """列出第三方配置"""
        query = """
            SELECT source_type, config_name, is_active, updated_at
            FROM third_party_config WHERE is_active = 1
        """
        params = []
        if source_type:
            query += " AND source_type = ?"
            params.append(source_type)
        query += " ORDER BY source_type, updated_at DESC"
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
    
    # ==================== 通用执行方法 ====================
    
    def execute(self, sql: str, params: tuple = ()):
        """执行 SQL 语句（用于内部调用）"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(sql, params)
    
    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[Dict]:
        """查询单行"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row else None
    
    def fetch_all(self, sql: str, params: tuple = ()) -> List[Dict]:
        """查询多行"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]