#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/core/storage/orm/models.py

"""
ORM 数据表定义（SQLAlchemy）

所有数据库表模型集中定义在此文件中。
使用 SQLAlchemy 的 declarative_base。

设计原则：
- 不依赖任何第三方数据源 SDK
- 表结构与业务模型（Pydantic）分离
- 支持数据库迁移（Alembic）
- 所有表包含 created_at 和 updated_at 字段

表清单（16张表）：
1. orders: 订单表
2. trades: 交易记录表
3. positions: 持仓快照表
4. daily_equity: 每日权益表
5. funding_accounts: 资金账户表
6. third_party_config: 第三方服务配置表
7. strategy_params: 策略参数表
8. optimization_runs: 优化运行记录表
9. strategy_instances: 策略实例表
10. risk_rules: 风控规则表
11. backtest_tasks: 回测任务表
12. user_strategies: 用户自定义策略表
13. factor_definitions: 因子定义表
14. notifications: 通知消息表
15. notification_configs: 通知配置表
16. audit_logs: 审计日志表
"""

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, JSON,
    Boolean, Date, UniqueConstraint, Index, BigInteger
)
from sqlalchemy.orm import declarative_base
from datetime import datetime

# 创建 ORM 基类
Base = declarative_base()


class OrderModel(Base):
    """订单表"""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(64), unique=True, nullable=False)  # 订单号
    account_id = Column(String(64), nullable=False)             # 账户ID
    account_type = Column(String(16), nullable=False)           # 账户类型 sim/real
    symbol = Column(String(32), nullable=False)                 # 品种代码
    side = Column(String(8), nullable=False)                    # buy/sell
    order_type = Column(String(16), nullable=False)             # limit/market/stop
    quantity = Column(Float, nullable=False)                    # 订单数量
    price = Column(Float)                                        # 价格
    stop_price = Column(Float)                                   # 止损价
    status = Column(String(16), nullable=False)                 # 订单状态
    filled_quantity = Column(Float, default=0)                  # 已成交数量
    filled_price = Column(Float, default=0)                     # 成交均价
    commission = Column(Float, default=0)                       # 手续费
    user_id = Column(String(64))                                 # 用户ID（多租户隔离）
    plan_id = Column(String(64))                                 # 关联计划ID
    sub_plan_id = Column(String(64))                             # 关联子计划ID
    idempotent_key = Column(String(64))                          # 幂等键
    order_ref = Column(String(64))                               # 外部引用号
    strategy_id = Column(String(64))                             # 策略ID
    signal_type = Column(String(32))                             # 信号类型
    comment = Column(Text)                                       # 备注
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_orders_symbol", "symbol"),
        Index("idx_orders_status", "status"),
        Index("idx_orders_user_id", "user_id"),
        Index("idx_orders_created_at", "created_at"),
    )


class TradeModel(Base):
    """交易记录表"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)                 # 成交时间
    symbol = Column(String(32), nullable=False)                 # 品种代码
    side = Column(String(8), nullable=False)                    # buy/sell
    quantity = Column(Float, nullable=False)                    # 数量
    price = Column(Float, nullable=False)                       # 价格
    commission = Column(Float, default=0)                       # 手续费
    pnl = Column(Float, default=0)                              # 盈亏
    strategy_id = Column(String(64))                             # 策略ID
    signal_type = Column(String(32))                             # 信号类型
    order_ref = Column(String(64))                               # 订单引用号

    __table_args__ = (
        Index("idx_trades_symbol", "symbol"),
        Index("idx_trades_timestamp", "timestamp"),
    )


class PositionModel(Base):
    """持仓快照表"""
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    account_id = Column(String(64), default="")                  # 账户ID（多账户支持）
    user_id = Column(String(64), default="")                     # 用户ID（多租户隔离）
    timestamp = Column(DateTime, nullable=False)                 # 快照时间
    symbol = Column(String(32), nullable=False)                 # 品种代码
    qty = Column(Float, nullable=False)                         # 持仓数量
    avg_price = Column(Float, nullable=False)                   # 持仓均价
    current_price = Column(Float, nullable=False)               # 当前价格
    unrealized_pnl = Column(Float, nullable=False)              # 浮动盈亏

    __table_args__ = (
        Index("idx_positions_symbol", "symbol"),
        Index("idx_positions_timestamp", "timestamp"),
        Index("idx_positions_user_id", "user_id"),
    )


class DailyEquityModel(Base):
    """每日权益表"""
    __tablename__ = "daily_equity"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(String(16), unique=True, nullable=False)      # 日期 YYYY-MM-DD
    total_equity = Column(Float, nullable=False)                # 总权益
    cash = Column(Float, nullable=False)                        # 现金
    market_value = Column(Float, nullable=False)                # 持仓市值
    unrealized_pnl = Column(Float, nullable=False)              # 浮动盈亏
    realized_pnl = Column(Float, nullable=False)                # 已实现盈亏
    daily_return = Column(Float, default=0)                     # 日收益率

    __table_args__ = (
        Index("idx_daily_equity_date", "date"),
    )


class FundingAccountModel(Base):
    """资金账户表（加密存储）"""
    __tablename__ = "funding_accounts"

    id = Column(String(64), primary_key=True)                   # 账户ID
    name = Column(String(64), nullable=False)                   # 账户名称
    account_type = Column(String(16), nullable=False)           # stock/futures/option/crypto
    account_mode = Column(String(16), default="builtin_sim")    # builtin_sim/external_sim/real
    broker = Column(String(32), nullable=False)                 # 券商/交易所
    account_number = Column(String(32))                          # 资金账号
    encrypted_password = Column(Text)                            # 加密密码
    encrypted_trade_password = Column(Text)                     # 加密交易密码
    trading_interface_config_id = Column(Integer)                # 关联交易接口配置ID
    user_id = Column(String(64))                                 # 用户ID（多租户隔离）
    status = Column(String(16), default="active")               # active/inactive/deleted
    balance = Column(Float, default=0)                          # 总资产
    available = Column(Float, default=0)                        # 可用资金
    frozen = Column(Float, default=0)                           # 冻结资金
    margin_used = Column(Float, default=0)                      # 已用保证金
    tier = Column(String(8), default="L1")                       # 账户等级 L1/L2/L3
    last_connection = Column(DateTime)                           # 最后连接时间
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_funding_accounts_user_id", "user_id"),
    )


class ThirdPartyConfigModel(Base):
    """第三方服务配置表（加密存储）"""
    __tablename__ = "third_party_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_type = Column(String(32), nullable=False)            # tushare/tqsdk/ctp/wecom等
    config_name = Column(String(32), nullable=False)            # 配置名称
    config_data = Column(Text, nullable=False)                  # 加密配置数据
    auth_type = Column(String(32), default="custom")            # token/username+password等
    is_default = Column(Integer, default=0)                     # 是否默认
    is_active = Column(Integer, default=1)                      # 是否启用
    user_id = Column(String(64))                                 # 用户ID（多租户隔离）
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("source_type", "config_name", name="uq_source_config"),
        Index("idx_third_party_config_source", "source_type"),
        Index("idx_third_party_config_user_id", "user_id"),
    )


class GatewayPriorityConfigModel(Base):
    """网关优先级配置表"""
    __tablename__ = "gateway_priority_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    gateway_type = Column(String(32), nullable=False, default="market_data")  # market_data / trading
    market_type = Column(String(32), nullable=False)                           # futures/stock/fund/index/option/forex
    source_name = Column(String(64), nullable=False)                           # sina/ctp/tqsdk/xtquant等
    priority_order = Column(Integer, nullable=False, default=0)                # 0=最高优先级
    is_enabled = Column(Integer, default=1)                                    # 是否启用
    usage_type = Column(String(32), nullable=False, default="realtime")        # realtime/history/trade
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("gateway_type", "market_type", "source_name", "usage_type",
                         name="uq_gateway_priority"),
        Index("idx_gateway_priority_gw", "gateway_type", "market_type", "usage_type"),
    )


class TradingInterfaceConfigModel(Base):
    """交易接口配置表"""
    __tablename__ = "trading_interface_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    config_name = Column(String(64), nullable=False)                # "SimNow仿真CTP", "中信期货实盘CTP"等
    executor_type = Column(String(32), nullable=False)              # ctp/tqsdk/xtquant/myquant/tiger/futu/ib/oes
    account_mode = Column(String(16), nullable=False)               # external_sim / real
    market_types = Column(String(128), nullable=False, default="futures")  # 逗号分隔
    third_party_config_id = Column(Integer)                          # FK → third_party_config.id
    extra_config = Column(Text)                                      # JSON: broker_id, td_address, front_address等
    is_default = Column(Integer, default=0)                         # 是否默认
    is_enabled = Column(Integer, default=1)                         # 是否启用
    priority_order = Column(Integer, default=0)                     # 同类型优先级
    user_id = Column(String(64))                                     # 用户ID
    description = Column(Text)                                       # 描述
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("config_name", "user_id", name="uq_tic_config_name"),
        Index("idx_tic_executor", "executor_type", "account_mode"),
        Index("idx_tic_user_id", "user_id"),
    )


class StrategyParamModel(Base):
    """策略参数表"""
    __tablename__ = "strategy_params"

    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_id = Column(String(64), nullable=False)            # 策略ID
    param_name = Column(String(64), nullable=False)             # 参数名称
    param_value = Column(Text, nullable=False)                  # 参数值
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class OptimizationRunModel(Base):
    """优化运行记录表"""
    __tablename__ = "optimization_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), default="")                     # 用户ID（多租户隔离）
    run_id = Column(String(64), unique=True, nullable=False)    # 优化任务ID
    symbol = Column(String(32), nullable=False)                 # 优化品种
    target_metric = Column(String(32), nullable=False)          # 目标指标
    param_ranges = Column(Text, nullable=False)                 # 参数范围 JSON
    best_params = Column(Text, nullable=False)                  # 最佳参数 JSON
    best_value = Column(Float, nullable=False)                  # 最佳值
    n_trials = Column(Integer, nullable=False)                  # 试验次数
    created_at = Column(DateTime, default=datetime.now)


class StrategyInstanceModel(Base):
    """策略实例表"""
    __tablename__ = "strategy_instances"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)                  # 实例名称
    strategy_code = Column(String(100), nullable=False)         # 策略代码
    symbols = Column(Text)                                       # 品种列表（逗号分隔）
    parameters = Column(Text)                                    # 策略参数 JSON
    initial_capital = Column(Float, default=100000.0)           # 初始资金
    start_date = Column(Date)                                    # 开始日期
    end_date = Column(Date)                                      # 结束日期
    status = Column(String(20), default="inactive")             # active/inactive
    user_id = Column(String(64))                                 # 用户ID（多租户隔离）
    description = Column(Text)                                   # 描述
    version = Column(Integer, default=1)                        # 乐观锁版本号
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_strategy_instances_user_id", "user_id"),
        Index("idx_strategy_instances_status", "status"),
    )


class RiskRuleModel(Base):
    """风控规则表"""
    __tablename__ = "risk_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)                  # 规则名称
    rule_type = Column(String(50), nullable=False)              # 规则类型
    parameters = Column(Text)                                    # 规则参数 JSON
    is_active = Column(Boolean, default=True)                   # 是否启用
    priority = Column(Integer, default=0)                       # 优先级
    user_id = Column(String(64))                                 # 用户ID（多租户隔离）
    description = Column(Text)                                   # 描述
    version = Column(Integer, default=1)                        # 乐观锁版本号
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_risk_rules_user_id", "user_id"),
        Index("idx_risk_rules_is_active", "is_active"),
    )


class BacktestTaskModel(Base):
    """回测任务表"""
    __tablename__ = "backtest_tasks"

    id = Column(String(64), primary_key=True)                   # 任务ID
    instance_id = Column(Integer)                                # 策略实例ID
    user_id = Column(String(64))                                 # 用户ID
    symbol = Column(String(32))                                  # 品种代码
    strategy_id = Column(String(64))                             # V9.5策略ID
    params = Column(Text)                                        # 策略参数 JSON
    start_date = Column(Date)                                    # 开始日期
    end_date = Column(Date)                                      # 结束日期
    initial_capital = Column(Float)                              # 初始资金
    commission_rate = Column(Float)                              # 手续费率
    slippage = Column(Float)                                     # 滑点
    status = Column(String(20), default="pending")              # pending/running/completed/failed
    result = Column(Text)                                        # 结果 JSON
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_backtest_tasks_user_id", "user_id"),
        Index("idx_backtest_tasks_status", "status"),
        Index("idx_backtest_tasks_strategy_id", "strategy_id"),
    )


class BacktestTradeModel(Base):
    """回测交易明细表"""
    __tablename__ = "backtest_trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trade_id = Column(String(64), nullable=False)                # 交易唯一标识
    task_id = Column(String(64), nullable=False)                  # 关联回测任务ID
    symbol = Column(String(32), nullable=False)                   # 品种代码
    user_id = Column(String(64))                                  # 用户ID
    entry_date = Column(String(32))                               # 开仓日期
    exit_date = Column(String(32))                                # 平仓日期
    entry_price = Column(Float, default=0)                        # 开仓价格
    exit_price = Column(Float, default=0)                         # 平仓价格
    size = Column(Float, default=0)                               # 交易数量
    pnl = Column(Float, default=0)                                # 盈亏金额
    return_pct = Column(Float, default=0)                         # 收益率(%)
    direction = Column(String(16), default="long")                # long/short
    status = Column(String(16), default="closed")                 # closed
    duration = Column(String(32))                                 # 持仓时长
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index("idx_backtest_trades_task_id", "task_id"),
        Index("idx_backtest_trades_user_id", "user_id"),
    )


class UserStrategyModel(Base):
    """用户自定义策略表"""
    __tablename__ = "user_strategies"

    id = Column(String(64), primary_key=True)                   # 策略ID
    user_id = Column(String(64), nullable=False)                # 用户ID
    name = Column(String(100), nullable=False)                  # 策略名称
    description = Column(Text)                                   # 描述
    code = Column(Text, nullable=False)                         # 策略源码（加密）
    strategy_type = Column(String(20), default="custom")        # custom/builtin
    status = Column(String(20), default="draft")                # draft/verified/active/inactive
    version = Column(Integer, default=1)                        # 版本号
    parent_template_id = Column(String(64))                     # 模板ID
    last_test_result = Column(Text)                              # 最近测试结果
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    deployed_at = Column(DateTime)                               # 部署时间

    __table_args__ = (
        Index("idx_user_strategies_user_id", "user_id"),
        Index("idx_user_strategies_status", "status"),
    )


class FactorDefinitionModel(Base):
    """因子定义表"""
    __tablename__ = "factor_definitions"

    id = Column(String(64), primary_key=True)                   # 因子ID
    name = Column(String(100), unique=True, nullable=False)     # 因子名称
    category = Column(String(50), nullable=False)               # technical/fundamental/custom
    description = Column(Text)                                   # 描述
    formula = Column(Text)                                       # 计算逻辑
    params_schema = Column(Text)                                 # 参数定义 JSON
    output_type = Column(String(20), default="numeric")         # numeric/binary/category
    status = Column(String(20), default="active")               # active/deprecated/draft
    is_builtin = Column(Boolean, default=False)                 # 是否内置
    creator_id = Column(String(64))                              # 创建者ID
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_factor_definitions_category", "category"),
        Index("idx_factor_definitions_status", "status"),
    )


class NotificationModel(Base):
    """通知消息表"""
    __tablename__ = "notifications"

    id = Column(String(64), primary_key=True)                   # 通知ID
    user_id = Column(String(64), nullable=False)                # 接收用户ID
    type = Column(String(30), nullable=False)                   # system/trade/risk/strategy/report
    channel = Column(String(20), default="inapp")               # inapp/wecom/dingtalk/email/sms
    title = Column(String(200), nullable=False)                 # 标题
    content = Column(Text, nullable=False)                      # 内容
    link = Column(String(500))                                   # 跳转链接
    is_read = Column(Boolean, default=False)                    # 是否已读
    is_sent = Column(Boolean, default=False)                    # 是否已发送
    sent_at = Column(DateTime)                                   # 发送时间
    read_at = Column(DateTime)                                   # 阅读时间
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index("idx_notifications_user_id", "user_id"),
        Index("idx_notifications_is_read", "is_read"),
        Index("idx_notifications_created_at", "created_at"),
    )


class NotificationConfigModel(Base):
    """通知配置表"""
    __tablename__ = "notification_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), unique=True, nullable=False)   # 用户ID
    enable_inapp = Column(Boolean, default=True)                # 启用站内通知
    enable_wecom = Column(Boolean, default=False)               # 启用企业微信
    wecom_webhook = Column(String(500))                          # 企业微信Webhook
    enable_dingtalk = Column(Boolean, default=False)            # 启用钉钉
    dingtalk_webhook = Column(String(500))                       # 钉钉Webhook
    enable_email = Column(Boolean, default=False)               # 启用邮件
    email_address = Column(String(200))                          # 邮箱地址
    enable_sms = Column(Boolean, default=False)                 # 启用短信
    phone_number = Column(String(20))                            # 手机号
    notify_trade_filled = Column(Boolean, default=True)         # 订单成交
    notify_trade_cancelled = Column(Boolean, default=True)      # 订单撤销
    notify_risk_triggered = Column(Boolean, default=True)       # 风控触发
    notify_strategy_start = Column(Boolean, default=True)       # 策略启动
    notify_strategy_stop = Column(Boolean, default=True)        # 策略停止
    notify_system_alert = Column(Boolean, default=True)         # 系统告警
    notify_daily_report = Column(Boolean, default=False)        # 每日报告
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_notification_configs_user_id", "user_id"),
    )


class AuditLogModel(Base):
    """审计日志表"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=False)                # 操作用户ID
    action = Column(String(50), nullable=False)                 # 操作类型
    resource = Column(String(50), nullable=False)               # 资源类型
    resource_id = Column(String(64))                             # 资源ID
    details = Column(Text)                                       # 操作详情 JSON
    ip_address = Column(String(45))                              # 客户端IP
    user_agent = Column(Text)                                    # 客户端信息
    status = Column(String(20), default="success")              # success/failure
    error_message = Column(Text)                                 # 错误信息
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_created_at", "created_at"),
        Index("idx_audit_logs_action", "action"),
    )


# ==================== V9.5 交易管道模型 ====================


class TradePlanModel(Base):
    """交易计划表"""
    __tablename__ = "trade_plans"

    id = Column(String(64), primary_key=True)                    # 计划UUID
    user_id = Column(String(64), nullable=False)                 # 用户ID
    name = Column(String(200), nullable=False)                   # 计划名称
    description = Column(Text)                                   # 描述
    mode = Column(String(20), nullable=False, default="simulation")  # backtest/simulation/live
    status = Column(String(20), nullable=False, default="draft")     # draft/active/paused/terminated
    initial_capital = Column(Float, nullable=False, default=0)       # 初始资金
    current_equity = Column(Float, nullable=False, default=0)        # 当前权益
    strategy_ids = Column(Text)                                     # JSON: 绑定的策略ID列表
    symbol_filter = Column(Text)                                    # JSON: 品种白名单（空=全允许）
    auto_approve = Column(Boolean, default=False)                   # 是否自动审批（实盘模式）
    risk_config = Column(Text)                                      # JSON: 风控参数覆盖
    account_id = Column(String(64))                                 # 关联资金账户ID
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_trade_plans_user", "user_id"),
        Index("idx_trade_plans_status", "status"),
    )


class SubPlanModel(Base):
    """子计划表（MECU）"""
    __tablename__ = "sub_plans"

    id = Column(String(64), primary_key=True)                    # 子计划UUID
    plan_id = Column(String(64), nullable=False, index=True)     # 所属计划ID
    name = Column(String(200), nullable=False)                   # 子计划名称
    allocated_capital = Column(Float, nullable=False, default=0)  # 分配资金
    current_equity = Column(Float, nullable=False, default=0)    # 当前权益
    weight = Column(Float, nullable=False, default=1.0)          # 权重
    assigned_markets = Column(Text)                              # JSON: 分配的市场列表
    assigned_symbols = Column(Text)                              # JSON: 分配的品种列表
    status = Column(String(20), nullable=False, default="active")  # active/paused/terminated
    tier = Column(String(8), default="L1")                       # L1/L2/L3 账户等级
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index("idx_sub_plans_plan", "plan_id"),
    )


class SignalApprovalModel(Base):
    """信号审批记录表"""
    __tablename__ = "signal_approvals"

    id = Column(String(64), primary_key=True)                    # 审批记录ID
    signal_id = Column(String(64), nullable=False)               # 信号UUID
    signal_data = Column(Text, nullable=False)                   # JSON: 完整信号数据
    plan_id = Column(String(64))                                 # 匹配的计划ID
    sub_plan_id = Column(String(64))                             # 匹配的子计划ID
    user_id = Column(String(64), nullable=False)                 # 用户ID
    status = Column(String(20), nullable=False, default="pending")  # pending/approved/rejected/expired
    reviewed_by = Column(String(64))                             # 审批人
    reviewed_at = Column(DateTime)                               # 审批时间
    created_at = Column(DateTime, default=datetime.now)
    expires_at = Column(DateTime)                                # 过期时间

    __table_args__ = (
        Index("idx_signal_approvals_status", "status", "user_id"),
    )