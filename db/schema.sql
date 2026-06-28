-- ============================================================
-- AgiQuant 数据库 Schema 完整建表脚本
-- ============================================================
-- 数据库类型: SQLite / MariaDB / PostgreSQL 兼容
-- 版本: V6.0
-- 更新日期: 2026-06-24
-- ============================================================
-- 使用说明:
--   1. 生产环境推荐使用 init_db.py 自动建表
--   2. 此脚本仅作为手动建表或紧急恢复时的备用
--   3. 部分数据库需要调整数据类型（如 MEDIUMTEXT → TEXT）
-- ============================================================

-- ============================================================
-- 表设计原则:
--   1. user_id 字段用于多租户数据隔离
--   2. version 字段用于乐观锁并发控制
--   3. 敏感字段（密码/密钥）仅存储加密值
--   4. created_at/updated_at 自动维护时间戳
-- ============================================================


-- ============================================================
-- 1. orders - 订单表
-- ============================================================
-- 字段说明:
--   id           : 订单唯一标识（UUID）
--   account_id   : 关联资金账户ID
--   account_type : sim(模拟) / real(实盘)
--   symbol       : 交易品种代码（如 rb2501.SHFE）
--   side         : buy(买入) / sell(卖出)
--   order_type   : limit(限价) / market(市价) / stop(止损)
--   quantity     : 订单数量（股/手）
--   price        : 限价单价格
--   stop_price   : 止损单触发价格
--   status       : pending(待提交) / submitted(已提交) / partial(部分成交)
--                  filled(已成交) / cancelled(已撤销) / rejected(已拒绝) / timeout(超时)
--   filled_quantity : 已成交数量
--   filled_price    : 成交均价
--   user_id      : 下单用户ID（用于多租户隔离）
--   order_ref    : 外部订单引用号（交易所/券商返回）
--   strategy_id  : 触发订单的策略ID
--   signal_type  : 触发订单的信号类型
--   comment      : 备注信息
--   created_at   : 订单创建时间
--   updated_at   : 最后更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS orders (
    id VARCHAR(64) PRIMARY KEY,
    account_id VARCHAR(64) NOT NULL,
    account_type VARCHAR(16) NOT NULL,
    symbol VARCHAR(32) NOT NULL,
    side VARCHAR(8) NOT NULL,
    order_type VARCHAR(16) NOT NULL,
    quantity FLOAT NOT NULL,
    price FLOAT,
    stop_price FLOAT,
    status VARCHAR(16) NOT NULL,
    filled_quantity FLOAT DEFAULT 0,
    filled_price FLOAT DEFAULT 0,
    user_id VARCHAR(64),
    order_ref VARCHAR(64),
    strategy_id VARCHAR(64),
    signal_type VARCHAR(32),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_orders_symbol ON orders(symbol);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_created_at ON orders(created_at);


-- ============================================================
-- 2. trades - 交易记录表
-- ============================================================
-- 字段说明:
--   id          : 自增主键
--   timestamp   : 成交时间
--   symbol      : 交易品种代码
--   side        : buy(买入) / sell(卖出)
--   quantity    : 成交数量
--   price       : 成交价格
--   commission  : 手续费
--   pnl         : 平仓盈亏（平仓时填写）
--   strategy_id : 触发交易的策略ID
--   signal_type : 触发交易的信号类型
--   order_ref   : 关联订单引用号
-- ============================================================
CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP NOT NULL,
    symbol VARCHAR(32) NOT NULL,
    side VARCHAR(8) NOT NULL,
    quantity FLOAT NOT NULL,
    price FLOAT NOT NULL,
    commission FLOAT DEFAULT 0,
    pnl FLOAT DEFAULT 0,
    strategy_id VARCHAR(64),
    signal_type VARCHAR(32),
    order_ref VARCHAR(64)
);

CREATE INDEX idx_trades_symbol ON trades(symbol);
CREATE INDEX idx_trades_timestamp ON trades(timestamp);


-- ============================================================
-- 3. positions - 持仓快照表
-- ============================================================
-- 字段说明:
--   id             : 自增主键
--   timestamp      : 快照时间
--   symbol         : 持仓品种代码
--   qty            : 持仓数量（正=多头，负=空头）
--   avg_price      : 持仓均价
--   current_price  : 当前市价
--   unrealized_pnl : 浮动盈亏
-- ============================================================
CREATE TABLE IF NOT EXISTS positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP NOT NULL,
    symbol VARCHAR(32) NOT NULL,
    qty FLOAT NOT NULL,
    avg_price FLOAT NOT NULL,
    current_price FLOAT NOT NULL,
    unrealized_pnl FLOAT NOT NULL
);

CREATE INDEX idx_positions_symbol ON positions(symbol);
CREATE INDEX idx_positions_timestamp ON positions(timestamp);


-- ============================================================
-- 4. daily_equity - 每日权益表
-- ============================================================
-- 字段说明:
--   id             : 自增主键
--   date           : 交易日期（YYYY-MM-DD）
--   total_equity   : 总权益（现金 + 持仓市值）
--   cash           : 可用现金
--   market_value   : 持仓市值
--   unrealized_pnl : 浮动盈亏
--   realized_pnl   : 已实现盈亏（当日）
--   daily_return   : 日收益率（%）
-- ============================================================
CREATE TABLE IF NOT EXISTS daily_equity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date VARCHAR(16) UNIQUE NOT NULL,
    total_equity FLOAT NOT NULL,
    cash FLOAT NOT NULL,
    market_value FLOAT NOT NULL,
    unrealized_pnl FLOAT NOT NULL,
    realized_pnl FLOAT NOT NULL,
    daily_return FLOAT DEFAULT 0
);

CREATE INDEX idx_daily_equity_date ON daily_equity(date);


-- ============================================================
-- 5. funding_accounts - 资金账户表
-- ============================================================
-- 字段说明:
--   id                         : 账户唯一标识
--   name                       : 账户名称（用户自定义）
--   account_type               : stock(股票) / futures(期货) / option(期权) / crypto(数字货币)
--   account_mode               : builtin_sim(内置仿真) / external_sim(外部仿真) / real(实盘)
--   broker                     : 券商/交易所名称
--   account_number             : 资金账号（明文存储）
--   encrypted_password         : 加密后的登录密码（AES-256-GCM）
--   encrypted_trade_password   : 加密后的交易密码（AES-256-GCM）
--   trading_interface_config_id: 关联交易接口配置ID（external_sim/real时必填）
--   user_id                    : 所属用户ID（多租户隔离）
--   status                     : active(活跃) / inactive(禁用) / error(错误)
--   created_at                 : 创建时间
--   updated_at                 : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS funding_accounts (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(64) NOT NULL,
    account_type VARCHAR(16) NOT NULL,
    account_mode VARCHAR(16) DEFAULT 'builtin_sim',
    broker VARCHAR(32) NOT NULL,
    account_number VARCHAR(32),
    encrypted_password TEXT,
    encrypted_trade_password TEXT,
    trading_interface_config_id INTEGER,
    user_id VARCHAR(64),
    status VARCHAR(16) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_funding_accounts_user_id ON funding_accounts(user_id);


-- ============================================================
-- 6. third_party_config - 第三方服务配置表
-- ============================================================
-- 字段说明:
--   id           : 自增主键
--   source_type  : 服务类型 (tushare/akshare/tqsdk/ctp/wecom/dingtalk等)
--   config_name  : 配置名称（同一类型可有多个配置）
--   config_data  : 加密后的配置数据（JSON格式，AES-256-GCM加密）
--   auth_type    : 认证类型 (token/username+password/api_key等)
--   is_default   : 是否默认配置 (1=是, 0=否)
--   is_active    : 是否启用 (1=启用, 0=禁用)
--   created_at   : 创建时间
--   updated_at   : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS third_party_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type VARCHAR(32) NOT NULL,
    config_name VARCHAR(32) NOT NULL,
    config_data TEXT NOT NULL,
    auth_type VARCHAR(32) DEFAULT 'custom',
    is_default INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_type, config_name)
);

CREATE INDEX idx_third_party_config_source ON third_party_config(source_type);


-- ============================================================
-- 6.5 gateway_priority_config - 网关优先级配置表
-- ============================================================
-- 字段说明:
--   id              : 自增主键
--   gateway_type    : 网关类型 (market_data=行情网关, trading=交易网关)
--   market_type     : 市场类型 (futures/stock/fund/index/option/forex)
--   source_name     : 数据源/交易接口名称 (sina/ctp/tqsdk/xtquant等)
--   priority_order  : 优先级顺序 (0=最高, 数字越大优先级越低)
--   is_enabled      : 是否启用 (1=启用, 0=禁用)
--   usage_type      : 用途类型 (realtime=实时行情, history=历史数据, trade=交易)
--   updated_at      : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS gateway_priority_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gateway_type VARCHAR(32) NOT NULL DEFAULT 'market_data',
    market_type VARCHAR(32) NOT NULL,
    source_name VARCHAR(64) NOT NULL,
    priority_order INTEGER NOT NULL DEFAULT 0,
    is_enabled INTEGER DEFAULT 1,
    usage_type VARCHAR(32) NOT NULL DEFAULT 'realtime',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(gateway_type, market_type, source_name, usage_type)
);

CREATE INDEX idx_gateway_priority_gw ON gateway_priority_config(gateway_type, market_type, usage_type);


-- ============================================================
-- 6.6 trading_interface_configs - 交易接口配置表
-- ============================================================
-- 字段说明:
--   id                   : 自增主键
--   config_name          : 配置名称（用户自定义，如"SimNow仿真CTP"、"中信期货实盘CTP"）
--   executor_type        : 执行器类型 (ctp/tqsdk/xtquant/myquant/tiger/futu/ib/oes)
--   account_mode         : 账户模式 (external_sim=外部仿真 / real=实盘)
--   market_types         : 适用市场 (逗号分隔: futures,stock,fund,option,forex)
--   third_party_config_id: 关联第三方凭证配置ID
--   extra_config         : 额外配置JSON（如ctp的broker_id/td_address/front_address等）
--   is_default           : 是否为该executor_type+account_mode组合的默认配置
--   is_enabled           : 是否启用
--   priority_order       : 同类型优先顺序
--   user_id              : 所属用户ID
--   description          : 描述
-- ============================================================
CREATE TABLE IF NOT EXISTS trading_interface_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_name VARCHAR(64) NOT NULL,
    executor_type VARCHAR(32) NOT NULL,
    account_mode VARCHAR(16) NOT NULL,
    market_types VARCHAR(128) NOT NULL DEFAULT 'futures',
    third_party_config_id INTEGER,
    extra_config TEXT,
    is_default INTEGER DEFAULT 0,
    is_enabled INTEGER DEFAULT 1,
    priority_order INTEGER DEFAULT 0,
    user_id VARCHAR(64),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(config_name, user_id)
);

CREATE INDEX idx_tic_executor ON trading_interface_configs(executor_type, account_mode);
CREATE INDEX idx_tic_user_id ON trading_interface_configs(user_id);


-- ============================================================
-- 7. strategy_params - 策略参数表
-- ============================================================
-- 字段说明:
--   id          : 自增主键
--   strategy_id : 策略ID
--   param_name  : 参数名称
--   param_value : 参数值（JSON或字符串）
--   updated_at  : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS strategy_params (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    strategy_id VARCHAR(64) NOT NULL,
    param_name VARCHAR(64) NOT NULL,
    param_value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 8. strategy_instances - 策略实例表
-- ============================================================
-- 字段说明:
--   id              : 自增主键
--   name            : 实例名称（用户自定义）
--   strategy_code   : 策略代码（s01_trend_follow 等）
--   symbols         : 交易品种列表（逗号分隔）
--   parameters      : 策略参数（JSON格式）
--   initial_capital : 初始资金
--   start_date      : 回测开始日期（可选）
--   end_date        : 回测结束日期（可选）
--   status          : active(激活) / inactive(停用)
--   user_id         : 所属用户ID（多租户隔离）
--   description     : 描述信息
--   created_at      : 创建时间
--   updated_at      : 更新时间
-- ============================================================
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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_strategy_instances_user_id ON strategy_instances(user_id);


-- ============================================================
-- 9. risk_rules - 风控规则表
-- ============================================================
-- 字段说明:
--   id          : 自增主键
--   name        : 规则名称
--   rule_type   : position_limit(仓位限制) / max_order_value(单笔最大金额)
--                 daily_max_loss(每日最大亏损) / trade_frequency_limit(交易频率限制)
--                 blacklist(黑名单管理) / stop_loss_profit(止损止盈)
--   parameters  : 规则参数（JSON格式）
--   is_active   : 是否启用 (1=启用, 0=禁用)
--   priority    : 优先级（数值越大优先级越高）
--   user_id     : 所属用户ID（多租户隔离）
--   description : 描述信息
--   version     : 乐观锁版本号（用于并发控制）
--   created_at  : 创建时间
--   updated_at  : 更新时间
-- ============================================================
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
);

CREATE INDEX idx_risk_rules_user_id ON risk_rules(user_id);


-- ============================================================
-- 10. backtest_tasks - 回测任务表
-- ============================================================
-- 字段说明:
--   id              : 任务唯一标识
--   instance_id     : 关联策略实例ID
--   user_id         : 所属用户ID
--   start_date      : 回测开始日期
--   end_date        : 回测结束日期
--   initial_capital : 初始资金
--   commission_rate : 手续费率
--   slippage        : 滑点
--   status          : pending(等待) / running(运行中) / completed(已完成) / failed(失败)
--   result          : 回测结果（JSON格式，包含收益曲线/指标等）
--   created_at      : 创建时间
--   updated_at      : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS backtest_tasks (
    id VARCHAR(64) PRIMARY KEY,
    instance_id INTEGER,
    user_id VARCHAR(64),
    start_date DATE,
    end_date DATE,
    initial_capital REAL,
    commission_rate REAL,
    slippage REAL,
    status VARCHAR(20) DEFAULT 'pending',
    result TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_backtest_tasks_user_id ON backtest_tasks(user_id);


-- ============================================================
-- 10.1 backtest_trades - 回测交易明细表
-- ============================================================
-- 字段说明:
--   trade_id     : 交易唯一标识（来自 VectorBT trades.records_readable）
--   task_id      : 关联回测任务ID
--   symbol       : 品种代码
--   user_id      : 用户ID（多租户隔离）
--   entry_date   : 开仓日期
--   exit_date    : 平仓日期
--   entry_price  : 开仓价格
--   exit_price   : 平仓价格
--   size         : 交易数量
--   pnl          : 盈亏金额
--   return_pct   : 收益率(%)
--   direction    : 方向 (long/short)
--   status       : 状态 (closed)
--   duration     : 持仓时长
-- ============================================================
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
);

CREATE INDEX idx_backtest_trades_task_id ON backtest_trades(task_id);
CREATE INDEX idx_backtest_trades_user_id ON backtest_trades(user_id);


-- ============================================================
-- 11. optimization_runs - 优化运行记录表
-- ============================================================
-- 字段说明:
--   id            : 自增主键
--   run_id        : 优化任务唯一标识
--   symbol        : 优化品种
--   target_metric : 目标指标 (sharpe_ratio / total_return / win_rate)
--   param_ranges  : 参数搜索范围（JSON格式）
--   best_params   : 最佳参数（JSON格式）
--   best_value    : 最佳目标值
--   n_trials      : 试验次数
--   created_at    : 创建时间
-- ============================================================
CREATE TABLE IF NOT EXISTS optimization_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id VARCHAR(64) UNIQUE NOT NULL,
    symbol VARCHAR(32) NOT NULL,
    target_metric VARCHAR(32) NOT NULL,
    param_ranges TEXT NOT NULL,
    best_params TEXT NOT NULL,
    best_value FLOAT NOT NULL,
    n_trials INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 12. user_strategies - 用户自定义策略表
-- ============================================================
-- 字段说明:
--   id                 : 策略唯一标识
--   user_id            : 所属用户ID
--   name               : 策略名称
--   description        : 策略描述
--   code               : 策略源码（Python代码）
--   strategy_type      : custom(自定义) / builtin(内置)
--   status             : draft(草稿) / verified(已验证) / active(已部署) / inactive(已停用)
--   version            : 版本号（每次修改+1）
--   parent_template_id : 基于的模板ID
--   last_test_result   : 最近测试结果（JSON格式）
--   created_at         : 创建时间
--   updated_at         : 更新时间
--   deployed_at        : 部署时间
-- ============================================================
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
);

CREATE INDEX idx_user_strategies_user_id ON user_strategies(user_id);


-- ============================================================
-- 13. factor_definitions - 因子定义表
-- ============================================================
-- 字段说明:
--   id           : 因子唯一标识
--   name         : 因子名称（唯一，如 RSI/MACD/ROE）
--   category     : 分类 (technical/fundamental/sentiment/custom)
--   description  : 因子描述
--   formula      : 计算逻辑（Python表达式或代码片段）
--   params_schema: 参数定义（JSON格式，含name/type/default/min/max）
--   output_type  : 输出类型 (numeric/binary/category)
--   status       : active(启用) / deprecated(废弃) / draft(草稿)
--   is_builtin   : 是否内置因子 (1=是, 0=自定义)
--   creator_id   : 创建者ID（自定义因子时填写）
--   created_at   : 创建时间
--   updated_at   : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS factor_definitions (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(50) NOT NULL,
    description TEXT,
    formula TEXT,
    params_schema TEXT,
    output_type VARCHAR(20) DEFAULT 'numeric',
    status VARCHAR(20) DEFAULT 'active',
    is_builtin BOOLEAN DEFAULT FALSE,
    creator_id VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_factor_definitions_category ON factor_definitions(category);


-- ============================================================
-- 14. notifications - 通知消息表
-- ============================================================
-- 字段说明:
--   id          : 通知唯一标识
--   user_id     : 接收用户ID
--   type        : system(系统) / trade(交易) / risk(风控) / strategy(策略) / report(报告)
--   channel     : inapp(站内) / wecom(企业微信) / dingtalk(钉钉) / email(邮件) / sms(短信)
--   title       : 通知标题
--   content     : 通知内容
--   link        : 跳转链接（如 /orders/xxx）
--   is_read     : 是否已读
--   is_sent     : 是否已成功发送
--   sent_at     : 发送时间
--   read_at     : 阅读时间
--   created_at  : 创建时间
-- ============================================================
CREATE TABLE IF NOT EXISTS notifications (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    type VARCHAR(30) NOT NULL,
    channel VARCHAR(20) DEFAULT 'inapp',
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    link VARCHAR(500),
    is_read BOOLEAN DEFAULT FALSE,
    is_sent BOOLEAN DEFAULT FALSE,
    sent_at TIMESTAMP,
    read_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_is_read ON notifications(is_read);


-- ============================================================
-- 15. notification_configs - 通知配置表
-- ============================================================
-- 字段说明:
--   id                      : 自增主键
--   user_id                 : 所属用户ID（唯一）
--   enable_inapp            : 启用站内通知
--   enable_wecom            : 启用企业微信
--   wecom_webhook           : 企业微信Webhook地址
--   enable_dingtalk         : 启用钉钉
--   dingtalk_webhook        : 钉钉Webhook地址
--   enable_email            : 启用邮件
--   email_address           : 接收邮箱
--   enable_sms              : 启用短信
--   phone_number            : 接收手机号
--   notify_trade_filled     : 订单成交通知
--   notify_trade_cancelled  : 订单撤销通知
--   notify_risk_triggered   : 风控触发通知
--   notify_strategy_start   : 策略启动通知
--   notify_strategy_stop    : 策略停止通知
--   notify_system_alert     : 系统告警通知
--   notify_daily_report     : 每日报告推送
--   updated_at              : 更新时间
-- ============================================================
CREATE TABLE IF NOT EXISTS notification_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id VARCHAR(64) NOT NULL UNIQUE,
    enable_inapp BOOLEAN DEFAULT TRUE,
    enable_wecom BOOLEAN DEFAULT FALSE,
    wecom_webhook VARCHAR(500),
    enable_dingtalk BOOLEAN DEFAULT FALSE,
    dingtalk_webhook VARCHAR(500),
    enable_email BOOLEAN DEFAULT FALSE,
    email_address VARCHAR(200),
    enable_sms BOOLEAN DEFAULT FALSE,
    phone_number VARCHAR(20),
    notify_trade_filled BOOLEAN DEFAULT TRUE,
    notify_trade_cancelled BOOLEAN DEFAULT TRUE,
    notify_risk_triggered BOOLEAN DEFAULT TRUE,
    notify_strategy_start BOOLEAN DEFAULT TRUE,
    notify_strategy_stop BOOLEAN DEFAULT TRUE,
    notify_system_alert BOOLEAN DEFAULT TRUE,
    notify_daily_report BOOLEAN DEFAULT FALSE,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notification_configs_user_id ON notification_configs(user_id);


-- ============================================================
-- 16. audit_logs - 审计日志表
-- ============================================================
-- 字段说明:
--   id            : 自增主键
--   user_id       : 操作用户ID
--   action        : 操作类型 (login/logout/order_create/strategy_start等)
--   resource      : 资源类型 (order/strategy/account/user/config等)
--   resource_id   : 资源ID
--   details       : 操作详情（JSON格式）
--   ip_address    : 客户端IP地址
--   user_agent    : 客户端User-Agent
--   status        : success(成功) / failure(失败)
--   error_message : 错误信息（失败时记录）
--   created_at    : 创建时间
-- ============================================================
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
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);