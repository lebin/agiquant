#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/database.py

"""
数据库管理器 - SQLAlchemy ORM

功能：
1. 支持 SQLite、MariaDB、PostgreSQL
2. 同步/异步双模式支持
3. 连接池管理
4. 表创建/删除
5. 通用 CRUD 操作
6. 账户管理操作
7. 第三方配置操作
8. 策略参数操作

设计原则（核心）：
1. create_tables() 只创建表，不导入任何业务模块
2. 不依赖任何第三方数据源 SDK
3. 使用 SQLAlchemy 的 declarative_base
4. 异步模式使用 asyncmy / asyncpg / aiosqlite
"""

from typing import AsyncGenerator, Optional, List, Dict, Any
from sqlalchemy import create_engine, desc, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from src.config.settings import settings
from src.core.utils.logger import logger
from src.core.storage.orm.models import Base


class DatabaseManager:
    """数据库管理器（支持同步/异步）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        """初始化数据库管理器"""
        self.db_url = settings.DATABASE_URL
        self._engine = None
        self._async_engine = None
        self._session_factory = None
        self._async_session_factory = None
        self._setup()

    def _setup(self):
        """初始化数据库连接"""
        db_url = self.db_url

        # ===== SQLite =====
        if db_url.startswith("sqlite"):
            # :memory: 模式下不同连接对应独立空数据库，必须用 StaticPool
            # 强制所有线程共享同一连接，否则 create_tables() 和 execute() 可能
            # 在不同线程中使用不同连接，导致 "no such table" 错误
            is_memory = ":memory:" in db_url
            engine_kwargs: Dict[str, Any] = {
                "connect_args": {"check_same_thread": False},
                "echo": settings.DB_ECHO,
            }
            if is_memory:
                engine_kwargs["poolclass"] = StaticPool
            self._engine = create_engine(db_url, **engine_kwargs)
            self._async_engine = create_async_engine(
                db_url.replace("sqlite://", "sqlite+aiosqlite://"),
                echo=settings.DB_ECHO
            )

        # ===== MariaDB =====
        elif db_url.startswith("mariadb"):
            self._engine = create_engine(
                db_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
            async_url = db_url.replace("mariadb://", "mariadb+asyncmy://")
            self._async_engine = create_async_engine(
                async_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )

        # ===== PostgreSQL =====
        elif db_url.startswith("postgresql"):
            self._engine = create_engine(
                db_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )
            async_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
            self._async_engine = create_async_engine(
                async_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                echo=settings.DB_ECHO
            )

        # ===== 其他（默认使用 SQLite） =====
        else:
            logger.warning(f"不支持的数据库类型: {db_url}，回退到 SQLite")
            self._engine = create_engine(
                "sqlite:///data/trading.db",
                connect_args={"check_same_thread": False},
                echo=settings.DB_ECHO
            )
            self._async_engine = create_async_engine(
                "sqlite+aiosqlite:///data/trading.db",
                echo=settings.DB_ECHO
            )

        self._session_factory = sessionmaker(bind=self._engine)
        self._async_session_factory = async_sessionmaker(
            bind=self._async_engine
        ) if self._async_engine else None

        logger.info(f"数据库连接成功: {db_url.split('://')[0]}://***")

    # ==================== Session 获取 ====================

    def get_session(self) -> Session:
        """获取同步 Session"""
        return self._session_factory()

    def get_async_session(self) -> AsyncSession:
        """获取异步 Session"""
        if not self._async_session_factory:
            raise RuntimeError("异步数据库连接未初始化")
        return self._async_session_factory()

    async def get_async_session_context(self) -> AsyncGenerator[AsyncSession, None]:
        """异步上下文管理器（用于 FastAPI 依赖注入）"""
        async with self.get_async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    @property
    def engine(self):
        return self._engine

    @property
    def async_engine(self):
        return self._async_engine

    # ==================== 表管理 ====================

    def create_tables(self):
        """创建所有数据库表"""
        Base.metadata.create_all(self._engine)

        # 创建额外的表（使用原生SQL - SQLite兼容）
        conn = self._engine.raw_connection()
        try:
            cursor = conn.cursor()

            # 策略实例表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS strategy_instances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(200) NOT NULL,
                    strategy_code VARCHAR(100) NOT NULL,
                    symbols TEXT,
                    parameters TEXT,
                    initial_capital REAL DEFAULT 100000.0,
                    start_date DATE,
                    end_date DATE,
                    status VARCHAR(20) DEFAULT 'inactive',
                    user_id VARCHAR(64),
                    description TEXT,
                    version INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 订单表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id VARCHAR(100) UNIQUE NOT NULL,
                    account_id VARCHAR(64),
                    account_type VARCHAR(16) DEFAULT 'sim',
                    symbol VARCHAR(50) NOT NULL,
                    side VARCHAR(10) NOT NULL,
                    order_type VARCHAR(20) NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL,
                    stop_price REAL,
                    filled_quantity REAL DEFAULT 0,
                    filled_price REAL DEFAULT 0,
                    status VARCHAR(20) DEFAULT 'pending',
                    commission REAL DEFAULT 0,
                    user_id VARCHAR(64),
                    idempotent_key VARCHAR(64),
                    order_ref VARCHAR(64),
                    strategy_id VARCHAR(64),
                    signal_type VARCHAR(32),
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 风控规则表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS risk_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(200) NOT NULL,
                    rule_type VARCHAR(50) NOT NULL,
                    parameters TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    priority INTEGER DEFAULT 0,
                    user_id VARCHAR(64),
                    description TEXT,
                    version INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 回测任务表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS backtest_tasks (
                    id VARCHAR(64) PRIMARY KEY,
                    instance_id INTEGER,
                    user_id VARCHAR(64),
                    symbol VARCHAR(32),
                    strategy_id VARCHAR(64),
                    params TEXT,
                    start_date DATE,
                    end_date DATE,
                    initial_capital REAL,
                    commission_rate REAL,
                    slippage REAL,
                    status VARCHAR(20) DEFAULT 'pending',
                    result TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 回测交易明细表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS backtest_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id VARCHAR(64) NOT NULL,
                    task_id VARCHAR(64) NOT NULL,
                    symbol VARCHAR(32) NOT NULL,
                    user_id VARCHAR(64),
                    entry_date VARCHAR(32),
                    exit_date VARCHAR(32),
                    entry_price REAL DEFAULT 0,
                    exit_price REAL DEFAULT 0,
                    size REAL DEFAULT 0,
                    pnl REAL DEFAULT 0,
                    return_pct REAL DEFAULT 0,
                    direction VARCHAR(16) DEFAULT 'long',
                    status VARCHAR(16) DEFAULT 'closed',
                    duration VARCHAR(32),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 用户自定义策略表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_strategies (
                    id VARCHAR(64) PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    description TEXT,
                    code TEXT NOT NULL,
                    strategy_type VARCHAR(20) DEFAULT 'custom',
                    status VARCHAR(20) DEFAULT 'draft',
                    version INTEGER DEFAULT 1,
                    parent_template_id VARCHAR(64),
                    last_test_result TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    deployed_at TIMESTAMP
                )
            """)

            # 因子定义表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS factor_definitions (
                    id VARCHAR(64) PRIMARY KEY,
                    name VARCHAR(100) NOT NULL UNIQUE,
                    category VARCHAR(50) NOT NULL,
                    description TEXT,
                    formula TEXT,
                    params_schema TEXT,
                    output_type VARCHAR(20) DEFAULT 'numeric',
                    status VARCHAR(20) DEFAULT 'active',
                    is_builtin BOOLEAN DEFAULT 0,
                    creator_id VARCHAR(64),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 通知表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notifications (
                    id VARCHAR(64) PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL,
                    type VARCHAR(30) NOT NULL,
                    channel VARCHAR(20) DEFAULT 'inapp',
                    title VARCHAR(200) NOT NULL,
                    content TEXT NOT NULL,
                    link VARCHAR(500),
                    is_read BOOLEAN DEFAULT 0,
                    is_sent BOOLEAN DEFAULT 0,
                    sent_at TIMESTAMP,
                    read_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 通知配置表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notification_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id VARCHAR(64) NOT NULL UNIQUE,
                    enable_inapp BOOLEAN DEFAULT 1,
                    enable_wecom BOOLEAN DEFAULT 0,
                    wecom_webhook VARCHAR(500),
                    enable_dingtalk BOOLEAN DEFAULT 0,
                    dingtalk_webhook VARCHAR(500),
                    enable_email BOOLEAN DEFAULT 0,
                    email_address VARCHAR(200),
                    enable_sms BOOLEAN DEFAULT 0,
                    phone_number VARCHAR(20),
                    notify_trade_filled BOOLEAN DEFAULT 1,
                    notify_trade_cancelled BOOLEAN DEFAULT 1,
                    notify_risk_triggered BOOLEAN DEFAULT 1,
                    notify_strategy_start BOOLEAN DEFAULT 1,
                    notify_strategy_stop BOOLEAN DEFAULT 1,
                    notify_system_alert BOOLEAN DEFAULT 1,
                    notify_daily_report BOOLEAN DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 审计日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id VARCHAR(64) NOT NULL,
                    action VARCHAR(50) NOT NULL,
                    resource VARCHAR(50) NOT NULL,
                    resource_id VARCHAR(64),
                    details TEXT,
                    ip_address VARCHAR(45),
                    user_agent TEXT,
                    status VARCHAR(20) DEFAULT 'success',
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 迁移：添加新列（如果不存在）
            self._migrate_backtest_tasks(cursor)

            conn.commit()
            logger.info("数据库表创建完成")
        finally:
            conn.close()

    def _migrate_backtest_tasks(self, cursor):
        """迁移backtest_tasks表：添加strategy_id和params列"""
        try:
            cursor.execute("PRAGMA table_info(backtest_tasks)")
            columns = {row[1] for row in cursor.fetchall()}
            if 'strategy_id' not in columns:
                cursor.execute("ALTER TABLE backtest_tasks ADD COLUMN strategy_id VARCHAR(64)")
                logger.info("迁移: 添加backtest_tasks.strategy_id列")
            if 'params' not in columns:
                cursor.execute("ALTER TABLE backtest_tasks ADD COLUMN params TEXT")
                logger.info("迁移: 添加backtest_tasks.params列")
        except Exception as e:
            logger.debug(f"backtest_tasks迁移跳过: {e}")

    def drop_tables(self):
        """删除所有数据库表（慎用）"""
        Base.metadata.drop_all(self._engine)
        logger.warning("数据库表已删除")

    def table_exists(self, table_name: str) -> bool:
        """检查表是否存在"""
        from sqlalchemy import inspect
        with self.get_session() as session:
            inspector = inspect(session.bind)
            return table_name in inspector.get_table_names()

    # ==================== 订单操作 ====================

    def save_order(self, order_data: dict):
        """保存订单"""
        from src.core.storage.orm.models import OrderModel
        with self.get_session() as session:
            order = OrderModel(**order_data)
            session.add(order)
            session.commit()

    def get_order(self, order_id: str):
        """获取订单"""
        from src.core.storage.orm.models import OrderModel
        with self.get_session() as session:
            return session.query(OrderModel).filter(OrderModel.order_id == order_id).first()

    def update_order_status(self, order_id: str, status: str) -> bool:
        """更新订单状态"""
        from src.core.storage.orm.models import OrderModel
        with self.get_session() as session:
            order = session.query(OrderModel).filter(OrderModel.order_id == order_id).first()
            if order:
                order.status = status
                session.commit()
                return True
            return False

    def get_orders(self, symbol: str = None, status: str = None,
                   limit: int = 100) -> List[Dict[str, Any]]:
        """获取订单列表"""
        from src.core.storage.orm.models import OrderModel
        with self.get_session() as session:
            query = session.query(OrderModel)
            if symbol:
                query = query.filter(OrderModel.symbol == symbol)
            if status:
                query = query.filter(OrderModel.status == status)
            results = query.order_by(desc(OrderModel.created_at)).limit(limit).all()
            return [{
                'id': r.id,
                'order_id': r.order_id,
                'account_id': r.account_id,
                'account_type': r.account_type,
                'symbol': r.symbol,
                'side': r.side,
                'order_type': r.order_type,
                'quantity': r.quantity,
                'price': r.price,
                'stop_price': r.stop_price,
                'status': r.status,
                'filled_quantity': r.filled_quantity,
                'filled_price': r.filled_price,
                'commission': r.commission,
                'user_id': r.user_id,
                'created_at': r.created_at,
                'updated_at': r.updated_at,
            } for r in results]

    # ==================== 交易记录操作 ====================

    def save_trade(self, trade_data: dict):
        """保存交易记录"""
        from src.core.storage.orm.models import TradeModel
        with self.get_session() as session:
            trade = TradeModel(**trade_data)
            session.add(trade)
            session.commit()

    def get_trades(self, symbol: str = None, start_date: str = None,
                   end_date: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """获取交易记录"""
        from src.core.storage.orm.models import TradeModel
        with self.get_session() as session:
            query = session.query(TradeModel)
            if symbol:
                query = query.filter(TradeModel.symbol == symbol)
            if start_date:
                query = query.filter(TradeModel.timestamp >= start_date)
            if end_date:
                query = query.filter(TradeModel.timestamp <= end_date)
            results = query.order_by(desc(TradeModel.timestamp)).limit(limit).all()
            return [{
                'id': r.id,
                'timestamp': r.timestamp,
                'symbol': r.symbol,
                'side': r.side,
                'quantity': r.quantity,
                'price': r.price,
                'commission': r.commission,
                'pnl': r.pnl,
                'strategy_id': r.strategy_id,
                'signal_type': r.signal_type,
                'order_ref': r.order_ref,
            } for r in results]

    def get_trades_by_strategy(self, strategy_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """根据策略ID获取交易记录"""
        return self.get_trades(symbol=None, start_date=None, end_date=None, limit=limit)

    # ==================== 持仓操作 ====================

    def save_position_snapshot(self, positions: dict):
        """保存持仓快照"""
        from src.core.storage.orm.models import PositionModel
        from datetime import datetime
        with self.get_session() as session:
            timestamp = datetime.now()
            for symbol, pos in positions.items():
                snapshot = PositionModel(
                    timestamp=timestamp,
                    symbol=symbol,
                    qty=pos.get('qty', 0),
                    avg_price=pos.get('avg_price', 0),
                    current_price=pos.get('current_price', 0),
                    unrealized_pnl=pos.get('unrealized_pnl', 0)
                )
                session.add(snapshot)
            session.commit()

    def get_latest_positions(self) -> List[Dict[str, Any]]:
        """获取最新持仓快照"""
        from src.core.storage.orm.models import PositionModel
        try:
            with self.get_session() as session:
                latest_time = session.query(PositionModel.timestamp).order_by(
                    desc(PositionModel.timestamp)
                ).first()
                if not latest_time:
                    return []
                results = session.query(PositionModel).filter(
                    PositionModel.timestamp == latest_time[0]
                ).all()
                return [{
                    'symbol': r.symbol,
                    'qty': r.qty,
                    'avg_price': r.avg_price,
                    'current_price': r.current_price,
                    'unrealized_pnl': r.unrealized_pnl,
                } for r in results]
        except Exception as e:
            logger.debug(f"获取最新持仓失败（表可能不存在）: {e}")
            return []

    def get_position_history(self, symbol: str, limit: int = 100) -> List[Dict[str, Any]]:
        """获取指定品种的持仓历史"""
        from src.core.storage.orm.models import PositionModel
        with self.get_session() as session:
            results = session.query(PositionModel).filter(
                PositionModel.symbol == symbol
            ).order_by(desc(PositionModel.timestamp)).limit(limit).all()
            return [{
                'timestamp': r.timestamp,
                'symbol': r.symbol,
                'qty': r.qty,
                'avg_price': r.avg_price,
                'current_price': r.current_price,
                'unrealized_pnl': r.unrealized_pnl,
            } for r in results]

    # ==================== 每日权益操作 ====================

    def save_daily_equity(self, equity_data: dict):
        """保存每日权益"""
        from src.core.storage.orm.models import DailyEquityModel
        with self.get_session() as session:
            existing = session.query(DailyEquityModel).filter(
                DailyEquityModel.date == equity_data['date']
            ).first()
            if existing:
                for key, value in equity_data.items():
                    setattr(existing, key, value)
            else:
                equity = DailyEquityModel(**equity_data)
                session.add(equity)
            session.commit()

    def get_daily_equity(self, days: int = 30) -> List[Dict[str, Any]]:
        """获取每日权益"""
        from src.core.storage.orm.models import DailyEquityModel
        try:
            with self.get_session() as session:
                results = session.query(DailyEquityModel).order_by(
                    desc(DailyEquityModel.date)
                ).limit(days).all()
                return [{
                    'date': r.date,
                    'total_equity': r.total_equity,
                    'cash': r.cash,
                    'market_value': r.market_value,
                    'unrealized_pnl': r.unrealized_pnl,
                    'realized_pnl': r.realized_pnl,
                    'daily_return': r.daily_return,
                } for r in results]
        except Exception as e:
            logger.debug(f"获取每日权益失败（表可能不存在）: {e}")
            return []

    def get_latest_equity(self) -> Optional[Dict[str, Any]]:
        """获取最新权益数据"""
        results = self.get_daily_equity(days=1)
        return results[0] if results else None

    # ==================== 账户操作 ====================

    def save_account(self, account_data: dict):
        """保存资金账户"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            # 检查是否已存在
            existing = session.query(FundingAccountModel).filter(
                FundingAccountModel.id == account_data.get('id')
            ).first()
            if existing:
                for key, value in account_data.items():
                    setattr(existing, key, value)
                existing.updated_at = datetime.now()
            else:
                account = FundingAccountModel(**account_data)
                session.add(account)
            session.commit()

    def get_account(self, account_id: str):
        """获取资金账户"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            return session.query(FundingAccountModel).filter(
                FundingAccountModel.id == account_id
            ).first()

    def get_all_accounts(self, account_type: str = None) -> List[Dict[str, Any]]:
        """获取所有资金账户"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            query = session.query(FundingAccountModel)
            if account_type:
                query = query.filter(FundingAccountModel.account_type == account_type)
            results = query.order_by(desc(FundingAccountModel.created_at)).all()
            return [{
                'id': r.id,
                'name': r.name,
                'account_type': r.account_type,
                'account_mode': getattr(r, 'account_mode', 'builtin_sim'),
                'broker': r.broker,
                'account_number': r.account_number,
                'encrypted_password': r.encrypted_password,
                'encrypted_trade_password': r.encrypted_trade_password,
                'trading_interface_config_id': getattr(r, 'trading_interface_config_id', None),
                'user_id': r.user_id,
                'status': r.status,
                'balance': r.balance,
                'available': r.available,
                'frozen': r.frozen,
                'margin_used': r.margin_used,
                'last_connection': r.last_connection,
                'created_at': r.created_at,
                'updated_at': r.updated_at,
            } for r in results]

    def update_account_status(self, account_id: str, status: str) -> bool:
        """更新账户状态"""
        from src.core.storage.orm.models import FundingAccountModel
        with self.get_session() as session:
            account = session.query(FundingAccountModel).filter(
                FundingAccountModel.id == account_id
            ).first()
            if account:
                account.status = status
                account.updated_at = datetime.now()
                session.commit()
                return True
            return False

    # ==================== 第三方配置操作 ====================

    def save_third_party_config(self, source_type: str, config_name: str,
                                config_data: str, auth_type: str = "custom") -> bool:
        """保存第三方配置"""
        from src.core.storage.orm.models import ThirdPartyConfigModel
        from datetime import datetime
        with self.get_session() as session:
            existing = session.query(ThirdPartyConfigModel).filter(
                ThirdPartyConfigModel.source_type == source_type,
                ThirdPartyConfigModel.config_name == config_name
            ).first()
            if existing:
                existing.config_data = config_data
                existing.auth_type = auth_type
                existing.updated_at = datetime.now()
            else:
                config = ThirdPartyConfigModel(
                    source_type=source_type,
                    config_name=config_name,
                    config_data=config_data,
                    auth_type=auth_type,
                    is_active=1
                )
                session.add(config)
            session.commit()
            return True

    def get_third_party_config(self, source_type: str, config_name: str = "default") -> Optional[Dict[str, Any]]:
        """获取第三方配置"""
        from src.core.storage.orm.models import ThirdPartyConfigModel
        with self.get_session() as session:
            result = session.query(ThirdPartyConfigModel).filter(
                ThirdPartyConfigModel.source_type == source_type,
                ThirdPartyConfigModel.config_name == config_name,
                ThirdPartyConfigModel.is_active == 1
            ).first()
            if result:
                return {
                    'id': result.id,
                    'source_type': result.source_type,
                    'config_name': result.config_name,
                    'config_data': result.config_data,
                    'auth_type': result.auth_type,
                    'is_default': result.is_default,
                    'is_active': result.is_active,
                    'created_at': result.created_at,
                    'updated_at': result.updated_at,
                }
            return None

    def list_third_party_configs(self, source_type: str = None) -> List[Dict[str, Any]]:
        """列出第三方配置"""
        from src.core.storage.orm.models import ThirdPartyConfigModel
        with self.get_session() as session:
            query = session.query(ThirdPartyConfigModel).filter(
                ThirdPartyConfigModel.is_active == 1
            )
            if source_type:
                query = query.filter(ThirdPartyConfigModel.source_type == source_type)
            results = query.order_by(desc(ThirdPartyConfigModel.updated_at)).all()
            return [{
                'id': r.id,
                'source_type': r.source_type,
                'config_name': r.config_name,
                'auth_type': r.auth_type,
                'is_default': r.is_default,
                'is_active': r.is_active,
                'created_at': r.created_at,
                'updated_at': r.updated_at,
            } for r in results]

    # ==================== 网关优先级配置操作 ====================

    def get_gateway_priorities(self, gateway_type: str, market_type: str = None,
                                usage_type: str = None) -> List[Dict[str, Any]]:
        """获取网关优先级配置"""
        from src.core.storage.orm.models import GatewayPriorityConfigModel
        with self.get_session() as session:
            query = session.query(GatewayPriorityConfigModel).filter(
                GatewayPriorityConfigModel.gateway_type == gateway_type
            )
            if market_type:
                query = query.filter(GatewayPriorityConfigModel.market_type == market_type)
            if usage_type:
                query = query.filter(GatewayPriorityConfigModel.usage_type == usage_type)
            results = query.order_by(GatewayPriorityConfigModel.priority_order.asc()).all()
            return [{
                'id': r.id,
                'gateway_type': r.gateway_type,
                'market_type': r.market_type,
                'source_name': r.source_name,
                'priority_order': r.priority_order,
                'is_enabled': r.is_enabled,
                'usage_type': r.usage_type,
                'updated_at': r.updated_at,
            } for r in results]

    def save_gateway_priorities(self, gateway_type: str, market_type: str,
                                 usage_type: str, items: List[Dict[str, Any]]) -> bool:
        """批量保存网关优先级配置（全量替换该组配置）"""
        from src.core.storage.orm.models import GatewayPriorityConfigModel
        from datetime import datetime
        with self.get_session() as session:
            # 删除旧配置
            session.query(GatewayPriorityConfigModel).filter(
                GatewayPriorityConfigModel.gateway_type == gateway_type,
                GatewayPriorityConfigModel.market_type == market_type,
                GatewayPriorityConfigModel.usage_type == usage_type,
            ).delete()
            # 插入新配置
            now = datetime.now()
            for item in items:
                config = GatewayPriorityConfigModel(
                    gateway_type=gateway_type,
                    market_type=market_type,
                    source_name=item.get("source_name", ""),
                    priority_order=item.get("priority_order", 0),
                    is_enabled=item.get("is_enabled", 1),
                    usage_type=usage_type,
                    updated_at=now,
                )
                session.add(config)
            session.commit()
            return True

    def get_gateway_priority_lists(self, gateway_type: str, market_type: str,
                                    usage_type: str) -> List[str]:
        """获取按优先级排序的启用数据源名称列表（供网关使用）"""
        from src.core.storage.orm.models import GatewayPriorityConfigModel
        with self.get_session() as session:
            results = session.query(GatewayPriorityConfigModel).filter(
                GatewayPriorityConfigModel.gateway_type == gateway_type,
                GatewayPriorityConfigModel.market_type == market_type,
                GatewayPriorityConfigModel.usage_type == usage_type,
                GatewayPriorityConfigModel.is_enabled == 1,
            ).order_by(GatewayPriorityConfigModel.priority_order.asc()).all()
            return [r.source_name for r in results]

    # ==================== 交易接口配置操作 ====================

    def create_trading_interface_config(self, config_data: Dict[str, Any]) -> int:
        """创建交易接口配置"""
        from src.core.storage.orm.models import TradingInterfaceConfigModel
        from datetime import datetime
        with self.get_session() as session:
            cfg = TradingInterfaceConfigModel(
                config_name=config_data.get("config_name", ""),
                executor_type=config_data.get("executor_type", ""),
                account_mode=config_data.get("account_mode", ""),
                market_types=config_data.get("market_types", "futures"),
                third_party_config_id=config_data.get("third_party_config_id"),
                extra_config=config_data.get("extra_config"),
                is_default=config_data.get("is_default", 0),
                is_enabled=config_data.get("is_enabled", 1),
                priority_order=config_data.get("priority_order", 0),
                user_id=config_data.get("user_id", ""),
                description=config_data.get("description", ""),
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )
            session.add(cfg)
            session.commit()
            return cfg.id

    def update_trading_interface_config(self, config_id: int, config_data: Dict[str, Any]) -> bool:
        """更新交易接口配置"""
        from src.core.storage.orm.models import TradingInterfaceConfigModel
        from datetime import datetime
        with self.get_session() as session:
            cfg = session.query(TradingInterfaceConfigModel).filter(
                TradingInterfaceConfigModel.id == config_id
            ).first()
            if not cfg:
                return False
            for key, value in config_data.items():
                if hasattr(cfg, key) and key != 'id':
                    setattr(cfg, key, value)
            cfg.updated_at = datetime.now()
            session.commit()
            return True

    def delete_trading_interface_config(self, config_id: int) -> bool:
        """删除交易接口配置"""
        from src.core.storage.orm.models import TradingInterfaceConfigModel
        with self.get_session() as session:
            result = session.query(TradingInterfaceConfigModel).filter(
                TradingInterfaceConfigModel.id == config_id
            ).delete()
            session.commit()
            return result > 0

    def get_trading_interface_config(self, config_id: int) -> Optional[Dict[str, Any]]:
        """获取单个交易接口配置"""
        from src.core.storage.orm.models import TradingInterfaceConfigModel
        with self.get_session() as session:
            cfg = session.query(TradingInterfaceConfigModel).filter(
                TradingInterfaceConfigModel.id == config_id
            ).first()
            if not cfg:
                return None
            return self._tic_to_dict(cfg)

    def list_trading_interface_configs(self, user_id: str = None, executor_type: str = None,
                                        account_mode: str = None, is_enabled: bool = None
                                        ) -> List[Dict[str, Any]]:
        """列出交易接口配置"""
        from src.core.storage.orm.models import TradingInterfaceConfigModel
        with self.get_session() as session:
            query = session.query(TradingInterfaceConfigModel)
            if user_id:
                query = query.filter(TradingInterfaceConfigModel.user_id == user_id)
            if executor_type:
                query = query.filter(TradingInterfaceConfigModel.executor_type == executor_type)
            if account_mode:
                query = query.filter(TradingInterfaceConfigModel.account_mode == account_mode)
            if is_enabled is not None:
                query = query.filter(TradingInterfaceConfigModel.is_enabled == (1 if is_enabled else 0))
            results = query.order_by(TradingInterfaceConfigModel.executor_type, TradingInterfaceConfigModel.priority_order).all()
            return [self._tic_to_dict(r) for r in results]

    def find_best_trading_interface_config(self, executor_type: str, account_mode: str,
                                            user_id: str = None) -> Optional[Dict[str, Any]]:
        """
        查找最匹配的交易接口配置
        优先返回 is_default=1 的配置，否则按 priority_order 排序取第一个启用项
        """
        from src.core.storage.orm.models import TradingInterfaceConfigModel
        with self.get_session() as session:
            query = session.query(TradingInterfaceConfigModel).filter(
                TradingInterfaceConfigModel.executor_type == executor_type,
                TradingInterfaceConfigModel.account_mode == account_mode,
                TradingInterfaceConfigModel.is_enabled == 1,
            )
            if user_id:
                query = query.filter(TradingInterfaceConfigModel.user_id == user_id)
            # 先尝试默认配置
            cfg = query.filter(TradingInterfaceConfigModel.is_default == 1).first()
            if cfg:
                return self._tic_to_dict(cfg)
            # 否则按优先级取第一个
            cfg = query.order_by(TradingInterfaceConfigModel.priority_order.asc()).first()
            if cfg:
                return self._tic_to_dict(cfg)
            return None

    def _tic_to_dict(self, cfg) -> Dict[str, Any]:
        """TradingInterfaceConfigModel → dict"""
        import json
        extra = {}
        if cfg.extra_config:
            try:
                extra = json.loads(cfg.extra_config)
            except (json.JSONDecodeError, TypeError):
                extra = {}
        return {
            'id': cfg.id,
            'config_name': cfg.config_name,
            'executor_type': cfg.executor_type,
            'account_mode': cfg.account_mode,
            'market_types': cfg.market_types,
            'third_party_config_id': cfg.third_party_config_id,
            'extra_config': extra,
            'is_default': cfg.is_default,
            'is_enabled': cfg.is_enabled,
            'priority_order': cfg.priority_order,
            'user_id': cfg.user_id,
            'description': cfg.description,
            'created_at': cfg.created_at,
            'updated_at': cfg.updated_at,
        }

    # ==================== 回测交易明细操作 ====================

    def get_backtest_trades(self, task_id: str) -> List[Dict]:
        """获取回测任务的逐笔交易明细"""
        try:
            from src.core.storage.orm.models import BacktestTradeModel
            with self.get_session() as session:
                trades = session.query(BacktestTradeModel).filter(
                    BacktestTradeModel.task_id == task_id
                ).order_by(BacktestTradeModel.entry_date).all()
                return [
                    {
                        'trade_id': t.trade_id,
                        'entry_date': t.entry_date,
                        'exit_date': t.exit_date,
                        'entry_price': t.entry_price,
                        'exit_price': t.exit_price,
                        'size': t.size,
                        'pnl': t.pnl,
                        'return_pct': t.return_pct,
                        'direction': t.direction,
                        'status': t.status,
                        'duration': t.duration,
                    }
                    for t in trades
                ]
        except Exception as e:
            logger.debug(f"获取回测交易明细失败: {e}")
            return []

    def delete_backtest_trades(self, task_id: str) -> bool:
        """删除回测任务的交易明细"""
        try:
            from src.core.storage.orm.models import BacktestTradeModel
            with self.get_session() as session:
                session.query(BacktestTradeModel).filter(
                    BacktestTradeModel.task_id == task_id
                ).delete()
                session.commit()
                return True
        except Exception as e:
            logger.warning(f"删除回测交易明细失败: {e}")
            return False

    # ==================== 策略参数操作 ====================

    def save_strategy_param(self, strategy_id: str, param_name: str, param_value: str) -> bool:
        """保存策略参数"""
        from src.core.storage.orm.models import StrategyParamModel
        from datetime import datetime
        with self.get_session() as session:
            existing = session.query(StrategyParamModel).filter(
                StrategyParamModel.strategy_id == strategy_id,
                StrategyParamModel.param_name == param_name
            ).first()
            if existing:
                existing.param_value = param_value
                existing.updated_at = datetime.now()
            else:
                param = StrategyParamModel(
                    strategy_id=strategy_id,
                    param_name=param_name,
                    param_value=param_value
                )
                session.add(param)
            session.commit()
            return True

    def get_strategy_params(self, strategy_id: str) -> Dict[str, str]:
        """获取策略参数"""
        from src.core.storage.orm.models import StrategyParamModel
        with self.get_session() as session:
            results = session.query(StrategyParamModel).filter(
                StrategyParamModel.strategy_id == strategy_id
            ).all()
            return {r.param_name: r.param_value for r in results}

    # ==================== 通用查询 ====================

    @staticmethod
    def _ensure_text(sql):
        """确保 sql 参数为字符串，兼容已传入 text() 对象的情况"""
        from sqlalchemy.sql.elements import TextClause
        if isinstance(sql, TextClause):
            return sql
        return text(sql)

    def execute(self, sql, params: dict = None):
        """执行原生 SQL"""
        with self.get_session() as session:
            result = session.execute(self._ensure_text(sql), params or {})
            session.commit()
            return result

    def fetch_one(self, sql, params: dict = None) -> Optional[Dict[str, Any]]:
        """查询单条记录"""
        with self.get_session() as session:
            result = session.execute(self._ensure_text(sql), params or {}).first()
            if result:
                if hasattr(result, '_mapping'):
                    return dict(result._mapping)
                return None
            return None

    def fetch_all(self, sql, params: dict = None) -> List[Dict[str, Any]]:
        """查询多条记录"""
        with self.get_session() as session:
            results = session.execute(self._ensure_text(sql), params or {}).all()
            return [dict(r._mapping) for r in results]


# 创建全局单例
db_manager = DatabaseManager()