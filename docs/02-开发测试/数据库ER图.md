# AgiQuant 数据库 ER 图

**版本**：V1.0
**制定日期**：2026年6月19日


## 一、ER 图总览

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                     │
│  ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐               │
│  │    orders       │     │    trades       │     │    positions    │               │
│  ├─────────────────┤     ├─────────────────┤     ├─────────────────┤               │
│  │ id (PK)         │     │ id (PK)         │     │ id (PK)         │               │
│  │ account_id      │───┐ │ timestamp       │     │ timestamp       │               │
│  │ account_type    │   │ │ symbol          │     │ symbol          │               │
│  │ symbol          │   │ │ side            │     │ qty             │               │
│  │ side            │   │ │ quantity        │     │ avg_price       │               │
│  │ order_type      │   │ │ price           │     │ current_price   │               │
│  │ quantity        │   │ │ commission      │     │ unrealized_pnl  │               │
│  │ price           │   │ │ pnl             │     └─────────────────┘               │
│  │ status          │   │ │ strategy_id     │                                       │
│  │ filled_quantity │   │ │ signal_type     │     ┌─────────────────┐               │
│  │ created_at      │   │ └─────────────────┘     │  daily_equity   │               │
│  │ updated_at      │   │                         ├─────────────────┤               │
│  │ strategy_id     │   │                         │ id (PK)         │               │
│  │ signal_type     │   │                         │ date (UNIQUE)   │               │
│  └─────────────────┘   │                         │ total_equity    │               │
│                        │                         │ cash            │               │
│  ┌─────────────────┐   │                         │ market_value    │               │
│  │ funding_accounts│   │                         │ unrealized_pnl  │               │
│  ├─────────────────┤   │                         │ realized_pnl    │               │
│  │ id (PK)         │   │                         │ daily_return    │               │
│  │ name            │   │                         └─────────────────┘               │
│  │ account_type    │   │                                                           │
│  │ broker          │   │                                                           │
│  │ account_number  │   │         ┌─────────────────────────────────────┐           │
│  │ encrypted_*     │   │         │         optimization_runs          │           │
│  │ status          │   │         ├─────────────────────────────────────┤           │
│  │ created_at      │   │         │ id (PK)                            │           │
│  │ updated_at      │   │         │ run_id (UNIQUE)                    │           │
│  └─────────────────┘   │         │ symbol                             │           │
│                        │         │ target_metric                      │           │
│  ┌─────────────────┐   │         │ param_ranges                       │           │
│  │third_party_conf │   │         │ best_params                        │           │
│  ├─────────────────┤   │         │ best_value                         │           │
│  │ id (PK)         │   │         │ n_trials                           │           │
│  │ source_type     │   │         │ created_at                         │           │
│  │ config_name     │   │         └─────────────────────────────────────┘           │
│  │ config_data     │   │                        │                                    │
│  │ auth_type       │   │                        │ 1:N                                │
│  │ is_active       │   │                        │                                    │
│  │ created_at      │   │         ┌─────────────────────────────────────┐           │
│  │ updated_at      │   │         │      optimization_trials           │           │
│  └─────────────────┘   │         ├─────────────────────────────────────┤           │
│                        │         │ id (PK)                            │           │
│  ┌─────────────────┐   │         │ run_id (FK) ──────────────────────┤           │
│  │ strategy_params │   │         │ trial_number                       │           │
│  ├─────────────────┤   │         │ params                             │           │
│  │ id (PK)         │   │         │ value                              │           │
│  │ strategy_id     │   │         │ created_at                         │           │
│  │ param_name      │   │         └─────────────────────────────────────┘           │
│  │ param_value     │   │                                                           │
│  │ updated_at      │   │         ┌─────────────────────────────────────┐           │
│  └─────────────────┘   │         │      account_snapshots             │           │
│                        │         ├─────────────────────────────────────┤           │
│  ┌─────────────────┐   │         │ id (PK)                            │           │
│  │strategy_positio │   │         │ account_id                         │           │
│  ├─────────────────┤   │         │ snapshot_time                      │           │
│  │ id (PK)         │   │         │ total_equity                       │           │
│  │ account_id      │───┼────┐   │ available_cash                     │           │
│  │ symbol          │   │    │   │ margin_used                        │           │
│  │ strategy_id     │   │    │   │ positions_json                     │           │
│  │ quantity        │   │    │   │ source                             │           │
│  │ avg_price       │   │    │   └─────────────────────────────────────┘           │
│  │ current_price   │   │    │                                                       │
│  │ status          │   │    └───────────────────────────────────────────────────────┘
│  │ last_sync_time  │   │
│  └─────────────────┘   │
│                        │
└────────────────────────┘
```


## 二、实体关系说明

### 2.1 表间关系总览

| 主表 | 关联表 | 关系类型 | 关联字段 |
|------|--------|----------|----------|
| `funding_accounts` | `orders` | 1:N | `account_id` |
| `funding_accounts` | `strategy_positions` | 1:N | `account_id` |
| `funding_accounts` | `account_snapshots` | 1:N | `account_id` |
| `optimization_runs` | `optimization_trials` | 1:N | `run_id` |


## 三、核心表字段汇总

### 3.1 orders — 订单表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | String(64) | PK | 订单ID |
| `account_id` | String(64) | NOT NULL | 账户ID |
| `account_type` | String(16) | NOT NULL | 账户类型 |
| `symbol` | String(32) | NOT NULL, INDEX | 品种代码 |
| `side` | String(8) | NOT NULL | 方向 |
| `order_type` | String(16) | NOT NULL | 订单类型 |
| `quantity` | Float | NOT NULL | 委托数量 |
| `price` | Float | | 委托价格 |
| `stop_price` | Float | | 止损价格 |
| `status` | String(16) | NOT NULL, INDEX | 订单状态 |
| `filled_quantity` | Float | DEFAULT 0 | 已成交数量 |
| `filled_price` | Float | DEFAULT 0 | 成交均价 |
| `created_at` | DateTime | NOT NULL, INDEX | 创建时间 |
| `updated_at` | DateTime | NOT NULL | 更新时间 |
| `order_ref` | String(64) | | 外部订单号 |
| `strategy_id` | String(64) | | 策略ID |
| `signal_type` | String(32) | | 信号类型 |
| `comment` | Text | | 备注 |

### 3.2 trades — 交易记录表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | Integer | PK AUTO_INCREMENT | 自增ID |
| `timestamp` | DateTime | NOT NULL, INDEX | 成交时间 |
| `symbol` | String(32) | NOT NULL, INDEX | 品种代码 |
| `side` | String(8) | NOT NULL | 方向 |
| `quantity` | Float | NOT NULL | 成交数量 |
| `price` | Float | NOT NULL | 成交价格 |
| `commission` | Float | DEFAULT 0 | 手续费 |
| `pnl` | Float | DEFAULT 0 | 盈亏 |
| `strategy_id` | String(64) | | 策略ID |
| `signal_type` | String(32) | | 信号类型 |
| `order_ref` | String(64) | | 关联订单号 |

### 3.3 positions — 持仓快照表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | Integer | PK AUTO_INCREMENT | 自增ID |
| `timestamp` | DateTime | NOT NULL, INDEX | 快照时间 |
| `symbol` | String(32) | NOT NULL, INDEX | 品种代码 |
| `qty` | Float | NOT NULL | 持仓数量 |
| `avg_price` | Float | NOT NULL | 持仓均价 |
| `current_price` | Float | NOT NULL | 当前价格 |
| `unrealized_pnl` | Float | NOT NULL | 浮动盈亏 |

### 3.4 daily_equity — 每日权益表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | Integer | PK AUTO_INCREMENT | 自增ID |
| `date` | String(16) | UNIQUE, INDEX | 日期 |
| `total_equity` | Float | NOT NULL | 总权益 |
| `cash` | Float | NOT NULL | 现金余额 |
| `market_value` | Float | NOT NULL | 持仓市值 |
| `unrealized_pnl` | Float | NOT NULL | 浮动盈亏 |
| `realized_pnl` | Float | NOT NULL | 已实现盈亏 |
| `daily_return` | Float | DEFAULT 0 | 日收益率 |


## 四、索引建议

| 表名 | 索引字段 | 用途 |
|------|----------|------|
| `orders` | `symbol`, `status`, `created_at` | 订单查询 |
| `trades` | `symbol`, `timestamp` | 交易查询 |
| `positions` | `symbol`, `timestamp` | 持仓历史 |
| `daily_equity` | `date` | 权益曲线 |
| `third_party_config` | `source_type` | 配置查询 |
| `account_snapshots` | `account_id`, `snapshot_time` | 账户快照 |
| `strategy_positions` | `account_id` | 策略持仓 |
| `optimization_runs` | `symbol`, `created_at` | 优化历史 |


## 五、数据库类型映射

| Python类型 | SQLite | MariaDB | PostgreSQL |
|------------|--------|---------|------------|
| `String` | TEXT | VARCHAR | VARCHAR |
| `Integer` | INTEGER | INT | INTEGER |
| `Float` | REAL | FLOAT | FLOAT |
| `DateTime` | TEXT | DATETIME | TIMESTAMP |
| `Text` | TEXT | TEXT | TEXT |
| `Boolean` | INTEGER | BOOLEAN | BOOLEAN |

---
