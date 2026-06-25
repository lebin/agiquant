# AgiQuant 完整测试说明文档

**文档版本**：V1.0
**制定日期**：2026年6月25日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0
**文档位置**：`docs/06-开发指南/AgiQuant 完整测试说明文档.md`


## 第一章：文档概述

### 1.1 编写目的

本文档全面、系统地阐述 AgiQuant 量化交易系统的完整测试体系，包括：

1. **测试架构**：测试分层、目录结构、技术选型
2. **测试覆盖**：所有 API 接口、单元模块、数据源、执行器、前端功能
3. **测试用例**：每个测试的详细说明、预期结果和日志输出
4. **运行指南**：如何运行各类测试、查看结果、生成报告
5. **持续集成**：CI/CD 集成方案

### 1.2 适用范围

本文档适用于：
- 测试工程师：编写和执行测试用例
- 开发工程师：理解测试覆盖，进行功能开发
- 运维工程师：部署测试环境，集成 CI/CD
- 项目经理：评估测试进度和质量

### 1.3 测试原则

| 原则 | 说明 |
|------|------|
| **全面覆盖** | 覆盖所有功能模块、API接口、数据源、执行器 |
| **隔离性** | 每个测试独立运行，不依赖其他测试 |
| **可重复性** | 测试结果可重复，不受环境因素影响 |
| **快速反馈** | 测试执行时间短，快速反馈问题 |
| **自动化** | 所有测试可自动化运行，集成到 CI/CD |


## 第二章：测试架构

### 2.1 测试分层

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           测试分层架构                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     前端测试 (E2E / Playwright)                     │    │
│  │  登录 → 仪表盘 → 行情 → 策略 → 回测 → 交易 → 风控 → 配置           │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     API 接口测试 (Pytest)                            │    │
│  │  auth │ market │ strategy │ backtest │ order │ risk │ account      │    │
│  │  portfolio │ config │ notification │ factor │ export │ audit        │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     集成测试 (Pytest)                                │    │
│  │  端到端交易 │ 回测→部署 │ 数据源切换 │ 执行器切换 │ 多租户          │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     单元测试 (Pytest)                                │    │
│  │  models │ storage │ utils │ security │ signal │ risk │ factor       │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                   数据源/执行器测试 (Pytest)                         │    │
│  │  14个数据源适配器 + 8个交易执行器                                    │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     安全测试 (Pytest)                                │    │
│  │  SQL注入 │ XSS │ 权限绕过 │ 限流 │ 加密                             │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     性能测试 (Pytest + Locust)                       │    │
│  │  API响应时间 │ 并发用户 │ 回测性能 │ WebSocket吞吐量                 │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     CLI 测试 (Bash + Python)                         │    │
│  │  manage.sh │ agiquant.sh │ web.sh │ verify.sh │ init_db.py          │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 测试目录结构

```
test/
├── __init__.py                          # 测试包初始化
├── conftest.py                          # pytest 配置和 fixtures
├── pytest.ini                           # pytest 配置文件
├── requirements-test.txt                # 测试依赖
├── run_all_tests.py                     # 测试运行入口
├── run_data_source_tests.py             # 数据源测试入口
├── run_executor_tests.py                # 执行器测试入口
│
├── api/                                 # API 接口测试 (20个文件)
│   ├── __init__.py
│   ├── test_auth.py                     # 认证接口 (9个用例)
│   ├── test_market.py                   # 行情接口 (7个用例)
│   ├── test_strategy.py                 # 策略接口 (8个用例)
│   ├── test_backtest.py                 # 回测接口 (6个用例)
│   ├── test_order.py                    # 订单接口 (6个用例)
│   ├── test_risk.py                     # 风控接口 (6个用例)
│   ├── test_account.py                  # 账户接口 (10个用例)
│   ├── test_portfolio.py                # 投资组合接口 (5个用例)
│   ├── test_config.py                   # 配置接口 (10个用例)
│   ├── test_notification.py             # 通知接口 (6个用例)
│   ├── test_factor.py                   # 因子接口 (5个用例)
│   ├── test_export.py                   # 策略导出接口 (5个用例)
│   ├── test_audit.py                    # 审计接口 (4个用例)
│   ├── test_health.py                   # 健康检查接口 (4个用例)
│   ├── test_optimizer.py                # 优化接口 (4个用例)
│   ├── test_attribution.py              # 归因接口 (4个用例)
│   ├── test_report.py                   # 报告接口 (4个用例)
│   ├── test_custom_strategy.py          # 自定义策略接口 (6个用例)
│   ├── test_websocket.py                # WebSocket接口 (3个用例)
│   └── test_api_integration.py          # API集成测试 (5个用例)
│
├── unit/                                # 单元测试 (9个文件)
│   ├── __init__.py
│   ├── test_models.py                   # 数据模型 (6个用例)
│   ├── test_storage.py                  # 存储层 (6个用例)
│   ├── test_utils.py                    # 工具函数 (6个用例)
│   ├── test_security.py                 # 安全模块 (6个用例)
│   ├── test_signal_detector.py          # 信号检测器 (6个用例)
│   ├── test_risk_calculator.py          # 风险计算器 (6个用例)
│   ├── test_factor_engine.py            # 因子引擎 (6个用例)
│   ├── test_notification_gateway.py     # 通知网关 (5个用例)
│   └── test_strategy_ensemble.py        # 策略组合 (5个用例)
│
├── unit/data_sources/                   # 数据源适配器测试 (10个文件)
│   ├── __init__.py
│   ├── test_simulated_adapter.py        # 模拟数据源 (8个用例)
│   ├── test_tqsdk_adapter.py            # TqSdk (9个用例)
│   ├── test_xtquant_adapter.py          # XTQuant (6个用例)
│   ├── test_ctp_adapter.py              # CTP (8个用例)
│   ├── test_myquant_adapter.py          # MyQuant (6个用例)
│   ├── test_joinquant_adapter.py        # JoinQuant (5个用例)
│   ├── test_ricequant_adapter.py        # RiceQuant (5个用例)
│   ├── test_tushare_adapter.py          # Tushare (6个用例)
│   ├── test_akshare_adapter.py          # AKShare (5个用例)
│   └── test_factory.py                  # 数据源工厂 (5个用例)
│
├── unit/executors/                      # 交易执行器测试 (6个文件)
│   ├── __init__.py
│   ├── test_tqsdk_executor.py           # TqSdk执行器 (7个用例)
│   ├── test_ctp_executor.py             # CTP执行器 (6个用例)
│   ├── test_xtquant_executor.py         # XTQuant执行器 (5个用例)
│   ├── test_myquant_executor.py         # MyQuant执行器 (5个用例)
│   ├── test_executor_factory.py         # 执行器工厂 (4个用例)
│   └── test_all_executors.py            # 所有执行器 (2个用例)
│
├── integration/                         # 集成测试 (6个文件)
│   ├── __init__.py
│   ├── test_end_to_end_trading.py       # 端到端交易 (3个用例)
│   ├── test_backtest_to_deploy.py       # 回测→部署 (3个用例)
│   ├── test_data_source_switch.py       # 数据源切换 (3个用例)
│   ├── test_executor_switch.py          # 执行器切换 (3个用例)
│   ├── test_websocket_reconnect.py      # WebSocket重连 (2个用例)
│   └── test_multi_tenant.py             # 多租户隔离 (3个用例)
│
├── performance/                         # 性能测试 (4个文件)
│   ├── __init__.py
│   ├── test_api_performance.py          # API性能 (4个用例)
│   ├── test_backtest_performance.py     # 回测性能 (2个用例)
│   ├── test_websocket_throughput.py     # WebSocket吞吐量 (2个用例)
│   └── test_concurrent_users.py         # 并发用户 (2个用例)
│
├── security/                            # 安全测试 (5个文件)
│   ├── __init__.py
│   ├── test_sql_injection.py            # SQL注入 (4个用例)
│   ├── test_xss.py                      # XSS (3个用例)
│   ├── test_permission_bypass.py        # 权限绕过 (4个用例)
│   ├── test_rate_limit.py               # 限流 (3个用例)
│   └── test_encryption.py               # 加密 (4个用例)
│
├── cli/                                 # CLI测试 (7个文件)
│   ├── __init__.py
│   ├── test_agiquant.sh                 # 后端脚本 (6个用例)
│   ├── test_web.sh                      # 前端脚本 (5个用例)
│   ├── test_manage.sh                   # 管理脚本 (5个用例)
│   ├── test_verify.sh                   # 验证脚本 (3个用例)
│   ├── test_init_db.py                  # 数据库初始化 (5个用例)
│   ├── test_backup.sh                   # 备份脚本 (3个用例)
│   └── test_full_workflow.sh            # 完整工作流 (1个用例)
│
├── frontend/                            # 前端测试 (Playwright)
│   ├── __init__.py
│   ├── test_login.spec.ts               # 登录 (5个用例)
│   ├── test_dashboard.spec.ts           # 仪表盘 (4个用例)
│   ├── test_market.spec.ts              # 行情中心 (6个用例)
│   ├── test_strategy.spec.ts            # 策略管理 (6个用例)
│   ├── test_backtest.spec.ts            # 回测分析 (5个用例)
│   ├── test_trading.spec.ts             # 交易 (6个用例)
│   ├── test_risk.spec.ts                # 风控 (5个用例)
│   ├── test_config.spec.ts              # 配置中心 (4个用例)
│   ├── test_account.spec.ts             # 账户管理 (4个用例)
│   ├── test_notification.spec.ts        # 消息通知 (4个用例)
│   └── test_permission.spec.ts          # 权限控制 (4个用例)
│
├── fixtures/                            # 测试数据
│   ├── __init__.py
│   ├── test_data.py                     # 测试数据
│   ├── mock_factories.py                # Mock工厂
│   ├── mock_executors.py                # Mock执行器
│   ├── test_strategy_code.py            # 测试策略代码
│   └── test_config.yaml                 # 测试配置
│
└── reports/                             # 测试报告输出目录
    ├── html/                            # HTML报告
    ├── junit/                           # JUnit XML报告
    └── coverage/                        # 覆盖率报告
```


## 第三章：API 接口测试

### 3.1 认证接口 (test_auth.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_login_success` | 正确用户名密码登录 | 返回token和用户信息 | ✅ 登录成功: admin |
| `test_login_failed_wrong_password` | 错误密码登录 | 返回401错误 | ✅ 密码错误登录被拒绝 |
| `test_login_failed_user_not_found` | 不存在的用户登录 | 返回401错误 | ✅ 不存在的用户登录被拒绝 |
| `test_get_user_info_success` | 获取当前用户信息 | 返回用户详细信息 | ✅ 获取用户信息成功: admin |
| `test_get_user_info_unauthorized` | 无Token获取用户信息 | 返回401错误 | ✅ 未授权访问被拒绝 |
| `test_refresh_token_success` | 刷新Token | 返回新Token | ✅ Token刷新成功 |
| `test_logout_success` | 用户登出 | Token失效 | ✅ 登出成功 |
| `test_change_password_success` | 修改密码 | 密码更新成功 | ✅ 修改密码成功 |
| `test_change_password_wrong_old` | 旧密码错误 | 返回400错误 | ✅ 旧密码错误被拒绝 |
| `test_get_verification_code` | 获取验证码 | 返回UUID | ✅ 获取验证码成功 |

### 3.2 行情接口 (test_market.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_symbol_list` | 获取品种列表 | 返回分页品种列表 | ✅ 获取品种列表成功: 120 个 |
| `test_symbol_list_with_filter` | 按市场过滤 | 返回指定市场品种 | ✅ 过滤期货品种成功 |
| `test_symbol_search` | 搜索品种 | 返回匹配品种 | ✅ 搜索品种成功: 找到 5 个 |
| `test_symbol_stats` | 获取品种统计 | 返回各市场数量 | ✅ 获取品种统计成功: 共 5000 个 |
| `test_kline_data_1d` | 获取日线K线 | 返回日线数据 | ✅ 获取日线K线成功: 50 条 |
| `test_kline_data_multiple_periods` | 多周期K线 | 各周期均成功 | ✅ 1m/5m/15m/... K线数据获取成功 |
| `test_kline_data_with_date_range` | 日期范围查询 | 返回指定范围数据 | ✅ 日期范围查询成功: 100 条 |
| `test_kline_data_invalid_period` | 无效周期 | 返回400错误 | ✅ 无效周期被拒绝 |
| `test_tick_data` | 获取Tick数据 | 返回实时行情 | ✅ Tick数据获取成功 |
| `test_intraday_data` | 获取分时图 | 返回分时数据 | ✅ 分时图数据获取成功: 330 条 |

### 3.3 策略接口 (test_strategy.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_strategy_list` | 获取策略列表 | 返回20个内置策略 | ✅ 获取策略列表成功: 20 个 |
| `test_strategy_plugins` | 获取策略插件 | 返回所有插件 | ✅ 获取策略插件成功: 20 个 |
| `test_strategy_status` | 获取策略状态 | 返回状态信息 | ✅ 获取策略状态成功: stopped |
| `test_strategy_start_stop` | 启动/停止策略 | 状态切换成功 | ✅ 策略启动成功: s01_trend_follow |
| `test_strategy_instance_crud` | 策略实例CRUD | 创建/查询/更新/删除均成功 | ✅ 创建实例成功: 1 |
| `test_custom_strategy_save_verify_deploy` | 自定义策略完整流程 | 保存/验证/部署/卸载均成功 | ✅ 自定义策略保存/验证/部署成功 |
| `test_custom_strategy_security_check` | 安全检查 | 危险代码被拒绝 | ✅ 危险代码被正确拦截 |

### 3.4 回测接口 (test_backtest.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_backtest_task_create` | 创建回测任务 | 任务创建成功 | ✅ 创建回测任务成功: BT001 |
| `test_backtest_task_list` | 获取任务列表 | 返回任务列表 | ✅ 获取回测任务列表成功: 10 个 |
| `test_backtest_task_detail` | 获取任务详情 | 返回任务详情 | ✅ 获取回测任务详情成功: BT001 |
| `test_backtest_task_delete` | 删除回测任务 | 任务删除成功 | ✅ 删除回测任务成功: BT001 |
| `test_backtest_report_generate` | 生成回测报告 | 报告生成成功 | ✅ 生成回测报告成功: /api/.../report.html |
| `test_portfolio_backtest` | 组合回测 | 组合回测执行成功 | ✅ 组合回测成功 |

### 3.5 订单接口 (test_order.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_order_create_limit` | 创建限价订单 | 订单创建成功 | ✅ 创建限价订单成功: ORD001 |
| `test_order_create_market` | 创建市价订单 | 订单创建成功 | ✅ 创建市价订单成功 |
| `test_order_create_idempotent` | 订单幂等性 | 重复提交返回相同订单 | ✅ 订单幂等性验证成功 |
| `test_order_list` | 获取订单列表 | 返回订单列表 | ✅ 获取订单列表成功: 50 个 |
| `test_order_detail` | 获取订单详情 | 返回订单详细信息 | ✅ 获取订单详情成功: 1 |
| `test_order_cancel` | 撤销订单 | 订单撤销成功 | ✅ 撤销订单成功: ORD001 |

### 3.6 风控接口 (test_risk.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_risk_rule_create` | 创建风控规则 | 规则创建成功 | ✅ 创建风控规则成功: 1 |
| `test_risk_rule_list` | 获取规则列表 | 返回规则列表 | ✅ 获取风控规则列表成功: 5 个 |
| `test_risk_rule_update` | 更新规则（乐观锁） | 规则更新成功 | ✅ 更新风控规则成功: 1 |
| `test_risk_rule_enable_disable` | 启用/禁用规则 | 状态切换成功 | ✅ 启用/禁用规则成功 |
| `test_risk_order_check` | 订单风控检查 | 返回检查结果 | ✅ 订单风控检查完成: 通过 |
| `test_risk_monitor` | 风险监控面板 | 返回监控数据 | ✅ 获取风险监控数据成功 |

### 3.7 账户接口 (test_account.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_create_account_success` | 创建账户成功 | 返回账户ID | ✅ 创建账户成功: ACC001 |
| `test_create_account_missing_fields` | 缺少必填字段 | 返回400错误 | ✅ 缺少必填字段被拒绝 |
| `test_list_accounts` | 获取账户列表 | 返回列表 | ✅ 获取账户列表成功: 3 个 |
| `test_get_account_detail` | 获取账户详情 | 返回详细信息 | ✅ 获取账户详情成功: ACC001 |
| `test_update_account` | 更新账户 | 更新成功 | ✅ 更新账户成功: ACC001 |
| `test_delete_account` | 删除账户（软删除） | 删除成功 | ✅ 删除账户成功: ACC001 |
| `test_sync_balance_success` | 同步余额 | 返回余额 | ✅ 同步余额成功: 100000.0 |
| `test_sync_balance_account_not_found` | 账户不存在 | 返回404错误 | ✅ 不存在的账户同步被拒绝 |
| `test_sync_positions_success` | 同步持仓 | 返回持仓数据 | ✅ 同步持仓成功: 3 条 |
| `test_account_equity_curve` | 获取资金曲线 | 返回曲线数据 | ✅ 获取资金曲线成功: 30 个数据点 |

### 3.8 配置接口 (test_config.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_data_sources_list` | 获取数据源列表 | 返回13个数据源 | ✅ 获取数据源列表成功: 13 个 |
| `test_data_source_health_check` | 数据源健康检查 | 返回连接状态 | ✅ 模拟数据源健康检查成功 |
| `test_data_source_enable_disable` | 启用/禁用数据源 | 状态切换成功 | ✅ 启用/禁用数据源成功 |
| `test_trading_interfaces_list` | 获取交易接口列表 | 返回8个接口 | ✅ 获取交易接口列表成功: 8 个 |
| `test_trading_interface_health_check` | 交易接口健康检查 | 返回连接状态 | ✅ 交易接口健康检查完成 |
| `test_symbol_data_source` | 按品种获取/设置数据源 | 操作成功 | ✅ 获取/设置品种数据源成功 |
| `test_symbol_trading_source` | 按品种获取/设置交易接口 | 操作成功 | ✅ 获取/设置品种交易接口成功 |
| `test_third_party_config` | 第三方配置CRUD | 全部成功 | ✅ 获取模板/更新/列表/验证成功 |

### 3.9 通知接口 (test_notification.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_unread_count` | 获取未读数量 | 返回数量 | ✅ 获取未读数量成功: 5 |
| `test_notification_list` | 获取通知列表 | 返回列表 | ✅ 获取通知列表成功: 25 个 |
| `test_mark_as_read` | 标记已读 | 标记成功 | ✅ 标记已读成功: NOTIF001 |
| `test_mark_all_read` | 全部标记已读 | 全部成功 | ✅ 全部标记已读成功 |
| `test_notification_config_get` | 获取通知配置 | 返回配置 | ✅ 获取通知配置成功 |
| `test_notification_config_update` | 更新通知配置 | 更新成功 | ✅ 更新通知配置成功 |

### 3.10 因子接口 (test_factor.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_factor_list` | 获取因子列表 | 返回33个因子 | ✅ 获取因子列表成功: 33 个 |
| `test_factor_detail` | 获取因子详情 | 返回详情 | ✅ 获取技术因子详情成功 |
| `test_factor_evaluate` | 因子评估 | 返回IC/IR/分组收益 | ✅ 因子评估完成: Rank IC=0.12 |
| `test_factor_evaluate_insufficient_data` | 数据不足 | 正确处理 | ✅ 数据不足时评估正确处理 |
| `test_factor_custom_register` | 注册自定义因子 | 注册成功 | ✅ 自定义因子注册成功 |

### 3.11 策略导出接口 (test_export.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_export_json` | 导出JSON格式 | 返回JSON | ✅ 导出JSON成功 |
| `test_export_backtrader` | 导出Backtrader格式 | 返回Python代码 | ✅ 导出Backtrader格式成功 |
| `test_export_vnpy` | 导出vnpy格式 | 返回Python代码 | ✅ 导出vnpy格式成功 |
| `test_export_miniqmt` | 导出miniQMT格式 | 返回Python代码 | ✅ 导出miniQMT格式成功 |
| `test_export_batch` | 批量导出ZIP | 返回ZIP文件 | ✅ 批量导出成功 |

### 3.12 WebSocket接口 (test_websocket.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_websocket_connection` | 建立连接 | 连接成功 | ✅ WebSocket连接成功 |
| `test_websocket_subscribe` | 订阅行情 | 收到数据 | ✅ WebSocket订阅成功 |
| `test_websocket_subscriptions_status` | 获取订阅状态 | 返回订阅信息 | ✅ 获取订阅状态成功 |


## 第四章：单元测试

### 4.1 数据模型测试 (test_models.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_order_status_transitions` | 订单状态转换 | 状态正确切换 | ✅ 订单状态转换测试通过 |
| `test_order_remaining_quantity` | 剩余数量计算 | 计算正确 | ✅ 剩余数量计算正确 |
| `test_position_pnl_calculation` | 盈亏计算 | 计算正确 | ✅ 盈亏计算正确: 500.0 |
| `test_account_type_properties` | 账户类型判断 | 判断正确 | ✅ 账户类型判断正确 |
| `test_signal_type_mapping` | 信号类型映射 | 映射正确 | ✅ 信号类型映射正确 |
| `test_signal_action_validation` | 信号动作验证 | 验证正确 | ✅ 信号动作验证正确 |

### 4.2 存储层测试 (test_storage.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_database_connection` | 数据库连接 | 连接成功 | ✅ 数据库连接测试通过 |
| `test_table_creation` | 表创建 | 所有表创建 | ✅ 表创建成功: 16 张表 |
| `test_crud_operations` | CRUD操作 | 全部成功 | ✅ CRUD操作测试通过 |
| `test_optimistic_lock` | 乐观锁 | 并发控制正确 | ✅ 乐观锁测试通过 |
| `test_transaction_rollback` | 事务回滚 | 异常时回滚 | ✅ 事务回滚测试通过 |
| `test_multi_tenant_isolation` | 多租户隔离 | 数据隔离 | ✅ 多租户隔离测试通过 |

### 4.3 信号检测器测试 (test_signal_detector.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_detect_top_reversal_day` | 顶部反转信号日 | 正确检测 | ✅ 顶部反转信号日检测正确 |
| `test_detect_bottom_reversal_day` | 底部反转信号日 | 正确检测 | ✅ 底部反转信号日检测正确 |
| `test_detect_double_bottom` | 双底形态 | 正确检测 | ✅ 双底形态检测正确 |
| `test_detect_breakout` | 突破形态 | 正确检测 | ✅ 突破形态检测正确 |
| `test_detect_exhaustion_gap` | 衰竭缺口 | 正确检测 | ✅ 衰竭缺口检测正确 |
| `test_analyze_priority` | 信号优先级 | 按优先级返回 | ✅ 信号优先级测试通过 |

### 4.4 风险计算器测试 (test_risk_calculator.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_var_historical` | VaR历史模拟法 | 计算正确 | ✅ VaR历史模拟法测试通过 |
| `test_var_parametric` | VaR参数法 | 计算正确 | ✅ VaR参数法测试通过 |
| `test_cvar` | CVaR计算 | 计算正确 | ✅ CVaR计算测试通过 |
| `test_sortino_ratio` | 索提诺比率 | 计算正确 | ✅ 索提诺比率测试通过 |
| `test_calmar_ratio` | 卡玛比率 | 计算正确 | ✅ 卡玛比率测试通过 |
| `test_win_loss_ratio` | 盈亏分布 | 统计正确 | ✅ 盈亏分布统计测试通过 |

### 4.5 因子引擎测试 (test_factor_engine.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_factor_registry` | 因子注册 | 注册成功 | ✅ 因子注册测试通过 |
| `test_factor_calculation` | 因子计算 | 计算正确 | ✅ 因子计算测试通过 |
| `test_factor_batch_calculation` | 批量计算 | 全部成功 | ✅ 批量计算测试通过 |
| `test_factor_standardization` | 因子标准化 | 标准化正确 | ✅ 因子标准化测试通过 |
| `test_factor_cache` | 因子缓存 | 缓存生效 | ✅ 因子缓存测试通过 |
| `test_builtin_factors_count` | 内置因子数量 | 33个 | ✅ 内置因子数量: 33 个 |


## 第五章：数据源适配器测试

### 5.1 模拟数据源 (test_simulated_adapter.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_get_history_compliant_mode` | 合规模式K线 | 返回仿真数据 | ✅ 合规模式K线获取成功: 100 条 |
| `test_get_history_original_mode` | 原始模式K线 | 返回原始数据 | ✅ 原始模式K线获取成功: 100 条 |
| `test_get_history_all_periods` | 所有周期 | 全部支持 | ✅ 1m/5m/.../1Y K线获取成功 |
| `test_get_history_stock_symbol` | 股票品种 | 返回数据 | ✅ 股票品种K线获取成功 |
| `test_get_history_with_fields_filter` | 字段过滤 | 只返回指定字段 | ✅ 字段过滤成功 |
| `test_get_full_tick` | 实时行情 | 返回行情 | ✅ 实时行情获取成功: 2 个品种 |
| `test_check_health` | 健康检查 | 始终健康 | ✅ 健康检查通过 |
| `test_compliant_data_irreversible` | 合规不可逆 | 无法还原原始 | ✅ 合规数据不可逆验证通过 |

### 5.2 TqSdk 数据源 (test_tqsdk_adapter.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_init_without_credentials` | 无凭证初始化 | 初始化成功 | ✅ 无凭证初始化成功 |
| `test_init_with_credentials` | 带凭证初始化 | 凭证匹配 | ✅ 带凭证初始化成功 |
| `test_sim_mode_default` | 默认模拟模式 | 模拟模式 | ✅ 模拟模式默认正确 |
| `test_real_mode` | 实盘模式 | 实盘模式 | ✅ 实盘模式配置成功 |
| `test_tqsdk_not_available` | 依赖缺失 | 抛出异常 | ✅ TqSdk不可用处理正确 |
| `test_ensure_connected_success` | 连接成功 | 连接建立 | ✅ 连接成功 |
| `test_ensure_connected_auth_failure` | 认证失败 | 抛出异常 | ✅ 认证失败处理正确 |
| `test_get_history` | 历史K线 | 返回数据 | ✅ 历史K线获取成功 |
| `test_get_full_tick` | 实时行情 | 返回行情 | ✅ 实时行情获取成功 |

### 5.3 CTP 数据源 (test_ctp_adapter.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_init_without_config` | 无配置初始化 | 初始化成功 | ✅ 无配置初始化成功 |
| `test_init_with_config` | 带配置初始化 | 配置匹配 | ✅ 带配置初始化成功 |
| `test_version_detection` | 版本检测 | 自动选择 | ✅ 标准版/测试版/Mini版检测成功 |
| `test_force_version` | 强制版本 | 使用指定版本 | ✅ 强制版本成功 |
| `test_ctp_not_available` | 依赖缺失 | 抛出异常 | ✅ CTP不可用处理正确 |
| `test_get_history_returns_empty` | 历史数据 | 返回空 | ✅ get_history正确返回空数据 |
| `test_subscribe` | 订阅行情 | 订阅成功 | ✅ 订阅成功 |

### 5.4 所有数据源测试汇总

| 数据源 | 测试文件 | 用例数 | 覆盖功能 |
|--------|----------|:------:|----------|
| 模拟数据源 | test_simulated_adapter.py | 8 | 合规/原始模式、17种周期、实时行情 |
| TqSdk | test_tqsdk_adapter.py | 9 | 认证、模拟/实盘、历史/实时 |
| XTQuant | test_xtquant_adapter.py | 6 | 账号认证、历史/实时 |
| CTP | test_ctp_adapter.py | 7 | 多版本、订阅、健康检查 |
| MyQuant | test_myquant_adapter.py | 6 | Token认证、历史/实时 |
| JoinQuant | test_joinquant_adapter.py | 5 | 用户名认证、历史K线 |
| RiceQuant | test_ricequant_adapter.py | 5 | License认证、历史K线 |
| Tushare | test_tushare_adapter.py | 6 | Token认证、股票/期货K线 |
| AKShare | test_akshare_adapter.py | 5 | 无认证、股票/期货/实时 |


## 第六章：交易执行器测试

### 6.1 TqSdk 执行器 (test_tqsdk_executor.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_init_without_credentials` | 无凭证初始化 | 初始化成功 | ✅ 无凭证初始化成功 |
| `test_init_with_credentials` | 带凭证初始化 | 凭证匹配 | ✅ 带凭证初始化成功 |
| `test_order_stock_limit` | 限价单 | 下单成功 | ✅ 限价单成功 |
| `test_order_stock_market` | 市价单 | 下单成功 | ✅ 市价单成功 |
| `test_cancel_order` | 撤单 | 撤单成功 | ✅ 撤单成功 |
| `test_get_positions` | 获取持仓 | 返回持仓 | ✅ 获取持仓成功 |

### 6.2 CTP 执行器 (test_ctp_executor.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_init_with_config` | 带配置初始化 | 配置匹配 | ✅ 带配置初始化成功 |
| `test_version_detection` | 版本检测 | 自动选择 | ✅ 版本检测成功 |
| `test_penetration_mode` | 穿透式监管 | 配置正确 | ✅ 穿透式监管配置成功 |
| `test_order_stock` | 下单 | 下单成功 | ✅ 下单成功 |
| `test_cancel_order` | 撤单 | 撤单成功 | ✅ 撤单成功 |
| `test_get_account_info` | 获取资金 | 返回资金 | ✅ 获取账户资金成功 |

### 6.3 所有执行器测试汇总

| 执行器 | 测试文件 | 用例数 | 覆盖功能 |
|--------|----------|:------:|----------|
| TqSdkExecutor | test_tqsdk_executor.py | 6 | 认证、限价/市价单、撤单、持仓 |
| CTPExecutor | test_ctp_executor.py | 6 | 多版本、穿透式、下单、撤单、资金 |
| XtQuantExecutor | test_xtquant_executor.py | 5 | 账号认证、下单、撤单、持仓 |
| MyQuantExecutor | test_myquant_executor.py | 5 | Token认证、下单、撤单、持仓 |
| ExecutorFactory | test_executor_factory.py | 4 | 懒加载、路由、配置集成 |
| AllExecutors | test_all_executors.py | 2 | 接口实现、方法签名 |


## 第七章：集成测试

### 7.1 端到端交易测试 (test_end_to_end_trading.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_complete_trading_workflow` | 完整交易流程 | 全部成功 | ✅ 策略实例已创建: 1 |
| | | | ✅ 获取行情数据成功: 50 条 |
| | | | ✅ 策略已激活 |
| | | | ✅ 订单已创建: ORD001 |
| | | | ✅ 风控检查通过: True |
| | | | ✅ 持仓查询成功: 3 个品种 |
| | | | ✅ 组合刷新成功 |
| | | | ✅ 组合概览: 总资产=100500.0 |
| | | | ✅ 归因分析完成 |

### 7.2 回测→部署测试 (test_backtest_to_deploy.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_backtest_to_deploy_workflow` | 回测到部署完整链路 | 全部成功 | ✅ 策略实例创建成功 |
| | | | ✅ 回测执行完成: 收益率 15.2% |
| | | | ✅ 策略验证通过 |
| | | | ✅ 策略部署成功 |
| | | | ✅ 策略激活成功 |

### 7.3 数据源切换测试 (test_data_source_switch.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_switch_data_source` | 切换数据源 | 切换成功 | ✅ 数据源切换成功: simulated → tqsdk |
| `test_fallback_on_failure` | 故障回退 | 自动回退 | ✅ 自动回退到模拟数据源 |
| `test_config_persistence` | 配置持久化 | 配置保存 | ✅ 配置持久化成功 |

### 7.4 执行器切换测试 (test_executor_switch.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_switch_executor` | 切换执行器 | 切换成功 | ✅ 执行器切换成功 |
| `test_executor_routing` | 按品种路由 | 正确路由 | ✅ 按品种路由成功 |
| `test_executor_config` | 执行器配置 | 配置生效 | ✅ 执行器配置成功 |

### 7.5 多租户测试 (test_multi_tenant.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_user_isolation` | 用户数据隔离 | 数据隔离 | ✅ 用户数据隔离验证通过 |
| `test_cross_user_access_denied` | 跨用户访问 | 被拒绝 | ✅ 跨用户访问被拒绝 |
| `test_shared_public_data` | 公共数据共享 | 可访问 | ✅ 公共数据共享正常 |


## 第八章：安全测试

### 8.1 SQL注入测试 (test_sql_injection.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_sql_injection_in_search` | 搜索接口注入 | 被拦截 | ✅ 过滤SQL注入: ' OR '1'='1 |
| `test_sql_injection_in_order_create` | 订单创建注入 | 被拦截 | ✅ 订单创建接口SQL注入防护正常 |
| `test_sql_injection_in_custom_strategy` | 自定义策略注入 | 被拦截 | ✅ 自定义策略SQL注入防护正常 |
| `test_sql_injection_in_parameter` | 参数注入 | 被拦截 | ✅ 参数化查询防护正常 |

### 8.2 权限绕过测试 (test_permission_bypass.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_unauthorized_access` | 未授权访问 | 返回401/403 | ✅ /api/v1/portfolio/summary 未授权访问被拒绝 |
| `test_cross_user_access` | 跨用户访问 | 被拒绝 | ✅ 跨用户访问隔离验证通过 |
| `test_permission_check_on_sensitive_operations` | 敏感操作权限 | 权限校验 | ✅ 敏感操作权限检查正常 |
| `test_role_based_access` | 角色权限 | 正确控制 | ✅ 角色权限控制正常 |

### 8.3 加密测试 (test_encryption.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_aes_encryption_decryption` | AES加密解密 | 正确往返 | ✅ AES加密解密测试通过 |
| `test_key_derivation` | 密钥派生 | 正确派生 | ✅ 密钥派生测试通过 |
| `test_encrypt_dict` | 字典加密 | 全部加密 | ✅ 字典加密测试通过 |
| `test_decrypt_failure` | 解密失败 | 抛出异常 | ✅ 解密失败处理正确 |


## 第九章：性能测试

### 9.1 API性能测试 (test_api_performance.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_api_response_time` | API响应时间 | P95 < 500ms | /api/v1/symbol/list: 45.2ms |
| | | | /api/v1/strategy/list: 38.7ms |
| | | | /api/v1/portfolio/summary: 52.3ms |
| `test_concurrent_requests` | 并发请求 | 全部成功 | ✅ 20个并发请求完成: 3250ms |
| `test_backtest_performance` | 回测性能 | < 10s | ✅ 回测完成: 3250ms |
| `test_kline_data_performance` | K线查询性能 | < 200ms | ✅ K线查询: 85.6ms |

### 9.2 WebSocket性能测试 (test_websocket_throughput.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_websocket_message_rate` | 消息速率 | > 100 msg/s | ✅ WebSocket消息速率: 125 msg/s |
| `test_websocket_multi_subscribe` | 多品种订阅 | 全部正常 | ✅ 多品种订阅性能测试通过 |

### 9.3 并发用户测试 (test_concurrent_users.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_10_concurrent_users` | 10并发用户 | 全部成功 | ✅ 10并发用户测试通过 |
| `test_50_concurrent_users` | 50并发用户 | 全部成功 | ✅ 50并发用户测试通过 |


## 第十章：CLI 测试

### 10.1 后端脚本测试 (test_agiquant.sh)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_info_command` | info命令 | 显示信息 | ✅ info命令执行成功 |
| `test_status_command` | status命令 | 显示状态 | ✅ status命令执行成功 |
| `test_logs_command` | logs命令 | 显示日志 | ✅ logs命令执行成功 |
| `test_help_display` | 帮助信息 | 显示帮助 | ✅ 帮助信息显示正确 |
| `test_invalid_command` | 无效命令 | 报错退出 | ✅ 无效命令正确报错 |

### 10.2 前端脚本测试 (test_web.sh)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_help_display` | 帮助信息 | 显示帮助 | ✅ 帮助信息显示正确 |
| `test_status_command` | status命令 | 显示状态 | ✅ status命令执行成功 |
| `test_logs_command` | logs命令 | 显示日志 | ✅ logs命令执行成功 |
| `test_invalid_command` | 无效命令 | 报错退出 | ✅ 无效命令正确报错 |
| `test_install_command` | install命令 | 命令可用 | ✅ install命令可用 |

### 10.3 数据库初始化测试 (test_init_db.py)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `test_script_exists` | 脚本存在 | 文件存在 | ✅ init_db.py文件存在 |
| `test_script_execution` | 脚本执行 | 执行成功 | ✅ 脚本执行成功 |
| `test_table_creation` | 表创建 | 所有表创建 | ✅ 所有表已创建(16张表) |
| `test_repeat_execution` | 重复执行 | 不报错 | ✅ 重复执行成功 |
| `test_cleanup` | 清理 | 成功 | ✅ 清理完成 |


## 第十一章：前端测试

### 11.1 登录测试 (test_login.spec.ts)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `should login with valid credentials` | 正确凭证登录 | 跳转仪表盘 | ✅ 登录成功，跳转到仪表盘 |
| `should fail with invalid password` | 错误密码 | 显示错误 | ✅ 显示"用户名或密码错误" |
| `should show validation errors` | 空表单提交 | 显示验证错误 | ✅ 显示"请输入用户名" |
| `should remember username` | 记住我 | 保存用户名 | ✅ 用户名已保存 |
| `should logout successfully` | 登出 | 跳转登录页 | ✅ 登出成功 |

### 11.2 行情中心测试 (test_market.spec.ts)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `should display market list` | 显示行情列表 | 列表显示 | ✅ 行情列表显示成功 |
| `should search symbol` | 搜索品种 | 显示结果 | ✅ 搜索"rb"显示相关品种 |
| `should switch market tab` | 切换市场 | 列表切换 | ✅ 切换到"期货"Tab |
| `should add to watchlist` | 添加自选 | 状态更新 | ✅ 已添加到自选 |
| `should navigate to kline` | 跳转K线 | 页面跳转 | ✅ 跳转到K线图页面 |
| `should display real-time quotes` | 实时行情 | 数据更新 | ✅ 实时行情更新成功 |

### 11.3 策略管理测试 (test_strategy.spec.ts)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `should display strategy list` | 显示策略列表 | 20个策略 | ✅ 策略列表显示成功 |
| `should filter strategies` | 筛选策略 | 正确过滤 | ✅ 按"趋势类"筛选成功 |
| `should start a strategy` | 启动策略 | 状态变更 | ✅ 策略已启动 |
| `should stop a strategy` | 停止策略 | 状态变更 | ✅ 策略已停止 |
| `should view strategy detail` | 查看详情 | 弹窗显示 | ✅ 策略详情显示成功 |
| `should create strategy instance` | 创建实例 | 实例创建 | ✅ 策略实例创建成功 |

### 11.4 回测分析测试 (test_backtest.spec.ts)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `should configure backtest` | 配置回测 | 表单填充 | ✅ 回测配置成功 |
| `should run backtest` | 执行回测 | 显示结果 | ✅ 回测执行完成 |
| `should display backtest results` | 显示结果 | 指标显示 | ✅ 回测结果显示成功 |
| `should view backtest report` | 查看报告 | 报告生成 | ✅ 回测报告生成成功 |
| `should delete backtest task` | 删除任务 | 任务删除 | ✅ 回测任务已删除 |

### 11.5 交易测试 (test_trading.spec.ts)

| 测试用例 | 功能说明 | 预期结果 | 日志输出 |
|----------|----------|----------|----------|
| `should create limit order` | 创建限价单 | 订单创建 | ✅ 限价单创建成功 |
| `should create market order` | 创建市价单 | 订单创建 | ✅ 市价单创建成功 |
| `should cancel order` | 撤单 | 状态更新 | ✅ 订单已撤销 |
| `should display order list` | 订单列表 | 列表显示 | ✅ 订单列表显示成功 |
| `should filter orders by status` | 筛选订单 | 正确过滤 | ✅ 按"待成交"筛选成功 |
| `should view order detail` | 查看详情 | 详情显示 | ✅ 订单详情显示成功 |


## 第十二章：测试运行指南

### 12.1 环境准备

```bash
# 1. 安装测试依赖
pip install -r test/requirements-test.txt

# 2. 安装Playwright浏览器（前端测试）
playwright install chromium

# 3. 设置测试环境变量
export DATABASE_URL="sqlite:///test/test.db"
export AITRADING_MASTER_KEY="test_master_key"
```

### 12.2 运行所有测试

```bash
# 运行所有测试
python test/run_all_tests.py

# 运行所有测试并生成覆盖率报告
python test/run_all_tests.py --coverage

# 运行所有测试并详细输出
python test/run_all_tests.py --verbose
```

### 12.3 运行特定测试

```bash
# 只运行API测试
python test/run_all_tests.py --api

# 只运行单元测试
python test/run_all_tests.py --unit

# 只运行数据源测试
python test/run_data_source_tests.py

# 只运行执行器测试
python test/run_executor_tests.py

# 只运行安全测试
python test/run_all_tests.py --security

# 只运行性能测试
python test/run_all_tests.py --performance

# 只运行CLI测试
bash test/cli/test_agiquant.sh
bash test/cli/test_web.sh
bash test/cli/test_manage.sh
```

### 12.4 运行单个测试文件

```bash
# 运行单个测试文件
pytest test/api/test_auth.py -v

# 运行单个测试用例
pytest test/api/test_auth.py::TestAuthAPI::test_login_success -v

# 运行带标记的测试
pytest -m "api" test/
pytest -m "unit" test/
pytest -m "integration" test/
pytest -m "security" test/
pytest -m "performance" test/
```

### 12.5 生成测试报告

```bash
# 生成HTML测试报告
pytest test/ --html=test/reports/html/report.html

# 生成JUnit XML报告
pytest test/ --junitxml=test/reports/junit/junit.xml

# 生成覆盖率报告
pytest test/ --cov=src --cov-report=html:test/reports/coverage
```


## 第十三章：测试统计

### 13.1 测试覆盖统计

| 测试类别 | 测试文件数 | 测试用例数 | 覆盖功能数 |
|----------|:----------:|:----------:|:----------:|
| API接口测试 | 20 | 110+ | 60+ |
| 单元测试 | 9 | 50+ | 40+ |
| 数据源测试 | 10 | 60+ | 50+ |
| 执行器测试 | 6 | 30+ | 25+ |
| 集成测试 | 6 | 20+ | 18+ |
| 安全测试 | 5 | 18+ | 15+ |
| 性能测试 | 4 | 10+ | 8 |
| CLI测试 | 7 | 25+ | 20+ |
| 前端测试 | 11 | 50+ | 40+ |
| **总计** | **78** | **373+** | **276+** |

### 13.2 测试执行时间

| 测试类别 | 预估执行时间 |
|----------|:------------:|
| API接口测试 | ~2分钟 |
| 单元测试 | ~30秒 |
| 数据源测试 | ~3分钟 |
| 执行器测试 | ~2分钟 |
| 集成测试 | ~5分钟 |
| 安全测试 | ~1分钟 |
| 性能测试 | ~5分钟 |
| CLI测试 | ~30秒 |
| 前端测试 | ~3分钟 |
| **总计** | **~22分钟** |


## 第十四章：持续集成

### 14.1 CI/CD 集成配置

```yaml
# .github/workflows/test.yml
name: AgiQuant Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.10, 3.11, 3.12]

    steps:
    - uses: actions/checkout@v3

    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r test/requirements-test.txt

    - name: Run tests
      run: |
        pytest test/ --cov=src --cov-report=xml --cov-report=html

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

### 14.2 测试通过标准

| 标准 | 要求 |
|------|------|
| 所有测试通过 | 100% 通过率 |
| 代码覆盖率 | ≥ 80% |
| API响应时间 | P95 < 500ms |
| 回测性能 | < 10s |
| 无安全漏洞 | 所有安全测试通过 |


**文档结束**
