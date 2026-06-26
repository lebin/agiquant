# AgiQuant 完整测试体系文档

**文档版本**：V2.1
**制定日期**：2026年6月25日
**最后更新**：2026年6月26日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0


## 第一章：文档概述

### 1.1 编写目的

本文档全面、系统地阐述 AgiQuant 量化交易系统的完整测试体系，包括测试架构、目录结构、测试用例说明、运行指南和持续集成方案。

### 1.2 适用范围

本文档适用于测试工程师、开发工程师、运维工程师和项目经理。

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
│  │  16个数据源适配器 + 9个交易执行器                                    │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     安全测试 (Pytest)                                │    │
│  │  SQL注入 │ XSS │ 权限绕过 │ 限流 │ 加密 │ 认证                       │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     性能测试 (Pytest)                                │    │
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
├── conftest.py                          # pytest 配置和 fixtures（完整）
├── pytest.ini                           # pytest 配置文件
├── requirements-test.txt                # 测试依赖
├── run_all_tests.py                     # 测试运行入口
├── run_api_tests.py                     # API测试入口
├── run_unit_tests.py                    # 单元测试入口
├── run_data_source_tests.py             # 数据源测试入口
├── run_executor_tests.py                # 执行器测试入口
├── run_integration_tests.py             # 集成测试入口
├── run_security_tests.py                # 安全测试入口
├── run_performance_tests.py             # 性能测试入口
├── run_cli_tests.py                     # CLI测试入口
├── run_complete_tests.py                # 完整测试入口
│
├── api/                                 # API 接口测试 (20个文件)
│   ├── __init__.py
│   ├── test_auth.py                     # 认证接口
│   ├── test_market.py                   # 行情接口
│   ├── test_strategy.py                 # 策略接口
│   ├── test_backtest.py                 # 回测接口
│   ├── test_order.py                    # 订单接口
│   ├── test_risk.py                     # 风控接口
│   ├── test_account.py                  # 账户接口
│   ├── test_portfolio.py                # 投资组合接口
│   ├── test_config.py                   # 配置接口
│   ├── test_notification.py             # 通知接口
│   ├── test_factor.py                   # 因子接口
│   ├── test_export.py                   # 策略导出接口
│   ├── test_audit.py                    # 审计接口
│   ├── test_health.py                   # 健康检查接口
│   ├── test_optimizer.py                # 优化接口
│   ├── test_attribution.py              # 归因接口
│   ├── test_report.py                   # 报告接口
│   ├── test_custom_strategy.py          # 自定义策略接口
│   ├── test_websocket.py                # WebSocket接口
│   └── test_api_integration.py          # API集成测试
│
├── unit/                                # 单元测试 (10个文件)
│   ├── __init__.py
│   ├── test_models.py                   # 数据模型
│   ├── test_storage.py                  # 存储层
│   ├── test_utils.py                    # 工具函数
│   ├── test_security.py                 # 安全模块
│   ├── test_signal_detector.py          # 信号检测器
│   ├── test_risk_calculator.py          # 风险计算器
│   ├── test_factor_engine.py            # 因子引擎
│   ├── test_notification_gateway.py     # 通知网关
│   └── test_strategy_ensemble.py        # 策略组合
│
├── unit/data_sources/                   # 数据源适配器测试 (16个文件)
│   ├── __init__.py
│   ├── test_simulated_adapter.py        # 模拟数据源
│   ├── test_tqsdk_adapter.py            # TqSdk
│   ├── test_xtquant_adapter.py          # XTQuant
│   ├── test_ctp_adapter.py              # CTP
│   ├── test_myquant_adapter.py          # MyQuant
│   ├── test_joinquant_adapter.py        # JoinQuant
│   ├── test_ricequant_adapter.py        # RiceQuant
│   ├── test_tushare_adapter.py          # Tushare
│   ├── test_akshare_adapter.py          # AKShare
│   ├── test_tickflow_adapter.py         # TickFlow
│   ├── test_tiger_adapter.py            # 老虎证券
│   ├── test_futu_adapter.py             # 富途证券
│   ├── test_ib_adapter.py               # 盈透证券
│   ├── test_oes_adapter.py              # 宽睿OES
│   ├── test_factory.py                  # 数据源工厂
│   └── test_data_source_registry.py     # 数据源注册表
│
├── unit/executors/                      # 交易执行器测试 (9个文件)
│   ├── __init__.py
│   ├── test_tqsdk_executor.py           # TqSdk执行器
│   ├── test_ctp_executor.py             # CTP执行器
│   ├── test_xtquant_executor.py         # XTQuant执行器
│   ├── test_myquant_executor.py         # MyQuant执行器
│   ├── test_tiger_executor.py           # 老虎证券执行器
│   ├── test_futu_executor.py            # 富途证券执行器
│   ├── test_ib_executor.py              # 盈透证券执行器
│   ├── test_oes_executor.py             # 宽睿OES执行器
│   └── test_executor_factory.py         # 执行器工厂
│
├── integration/                         # 集成测试 (8个文件)
│   ├── __init__.py
│   ├── test_end_to_end_trading.py       # 端到端交易
│   ├── test_backtest_to_deploy.py       # 回测→部署
│   ├── test_data_source_switch.py       # 数据源切换
│   ├── test_executor_switch.py          # 执行器切换
│   ├── test_websocket_reconnect.py      # WebSocket重连
│   ├── test_multi_tenant.py             # 多租户隔离
│   ├── test_signal_to_order.py          # 信号→订单流程
│   └── test_full_workflow.py            # 完整工作流
│
├── security/                            # 安全测试 (6个文件)
│   ├── __init__.py
│   ├── test_sql_injection.py            # SQL注入
│   ├── test_xss.py                      # XSS
│   ├── test_permission_bypass.py        # 权限绕过
│   ├── test_rate_limit.py               # 限流
│   ├── test_encryption.py               # 加密
│   └── test_authentication.py           # 认证安全
│
├── performance/                         # 性能测试 (5个文件)
│   ├── __init__.py
│   ├── test_api_performance.py          # API性能
│   ├── test_backtest_performance.py     # 回测性能
│   ├── test_websocket_throughput.py     # WebSocket吞吐量
│   ├── test_concurrent_users.py         # 并发用户
│   └── test_database_performance.py     # 数据库性能
│
├── cli/                                 # CLI测试 (10个文件)
│   ├── __init__.py
│   ├── test_agiquant.sh                 # 后端脚本
│   ├── test_web.sh                      # 前端脚本
│   ├── test_manage.sh                   # 管理脚本
│   ├── test_verify.sh                   # 验证脚本
│   ├── test_init_db.py                  # 数据库初始化
│   ├── test_backup.sh                   # 备份脚本
│   ├── test_import_config.sh            # 配置导入脚本
│   ├── test_health_check.sh             # 健康检查脚本
│   ├── test_full_workflow.sh            # 完整工作流
│   └── test_cleanup.sh                  # 清理脚本
│
├── fixtures/                            # 测试数据 (9个文件)
│   ├── __init__.py
│   ├── test_data.py                     # 测试数据
│   ├── mock_factories.py                # Mock工厂
│   ├── mock_executors.py                # Mock执行器
│   ├── mock_data_sources.py             # Mock数据源
│   ├── test_strategy_code.py            # 测试策略代码
│   ├── test_config.yaml                 # 测试配置
│   ├── test_environment.env             # 测试环境变量
│   └── test_orders.json                 # 测试订单数据
│
└── reports/                             # 测试报告输出目录
    ├── html/                            # HTML报告
    ├── junit/                           # JUnit XML报告
    ├── coverage/                        # 覆盖率报告
    ├── performance/                     # 性能报告
    └── logs/                            # 测试日志
```


## 第三章：测试文件统计

| 类别 | 文件数 | 测试用例数 | 状态 |
|------|:------:|:----------:|:----:|
| API接口测试 | 20 | 110+ | ✅ 完整 |
| 单元测试 | 10 | 55+ | ✅ 完整 |
| 数据源测试 | 16 | 90+ | ✅ 完整 |
| 执行器测试 | 9 | 50+ | ✅ 完整 |
| 集成测试 | 8 | 25+ | ✅ 完整 |
| 安全测试 | 6 | 30+ | ✅ 完整 |
| 性能测试 | 5 | 17+ | ✅ 完整 |
| CLI测试 | 10 | 45+ | ✅ 完整 |
| **总计** | **84** | **422+** | ✅ 全部完成 |


## 第四章：API 接口测试

### 4.1 认证接口 (test_auth.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_login_success` | 正确用户名密码登录 | 返回token和用户信息 |
| `test_login_failed_wrong_password` | 错误密码登录 | 返回401错误 |
| `test_login_failed_user_not_found` | 不存在的用户登录 | 返回401错误 |
| `test_get_user_info_success` | 获取当前用户信息 | 返回用户详细信息 |
| `test_get_user_info_unauthorized` | 无Token获取用户信息 | 返回401错误 |
| `test_refresh_token_success` | 刷新Token | 返回新Token |
| `test_logout_success` | 用户登出 | Token失效 |
| `test_change_password_success` | 修改密码 | 密码更新成功 |
| `test_change_password_wrong_old` | 旧密码错误 | 返回400错误 |
| `test_get_verification_code` | 获取验证码 | 返回UUID |

### 4.2 行情接口 (test_market.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_symbol_list` | 获取品种列表 | 返回分页品种列表 |
| `test_symbol_list_with_filter` | 按市场过滤 | 返回指定市场品种 |
| `test_symbol_search` | 搜索品种 | 返回匹配品种 |
| `test_symbol_stats` | 获取品种统计 | 返回各市场数量 |
| `test_kline_data_1d` | 获取日线K线 | 返回日线数据 |
| `test_kline_data_multiple_periods` | 多周期K线 | 各周期均成功 |
| `test_kline_data_with_date_range` | 日期范围查询 | 返回指定范围数据 |
| `test_kline_data_invalid_period` | 无效周期 | 返回400错误 |
| `test_tick_data` | 获取Tick数据 | 返回实时行情 |
| `test_intraday_data` | 获取分时图 | 返回分时数据 |

### 4.3 策略接口 (test_strategy.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_strategy_list` | 获取策略列表 | 返回20个内置策略 |
| `test_strategy_plugins` | 获取策略插件 | 返回所有插件 |
| `test_strategy_status` | 获取策略状态 | 返回状态信息 |
| `test_strategy_start_stop` | 启动/停止策略 | 状态切换成功 |
| `test_strategy_instance_crud` | 策略实例CRUD | 创建/查询/更新/删除均成功 |
| `test_custom_strategy_save_verify_deploy` | 自定义策略完整流程 | 保存/验证/部署/卸载均成功 |
| `test_custom_strategy_security_check` | 安全检查 | 危险代码被拒绝 |

### 4.4 回测接口 (test_backtest.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_backtest_task_create` | 创建回测任务 | 任务创建成功 |
| `test_backtest_task_list` | 获取任务列表 | 返回任务列表 |
| `test_backtest_task_detail` | 获取任务详情 | 返回任务详情 |
| `test_backtest_task_delete` | 删除回测任务 | 任务删除成功 |
| `test_backtest_report_generate` | 生成回测报告 | 报告生成成功 |
| `test_portfolio_backtest` | 组合回测 | 组合回测执行成功 |

### 4.5 订单接口 (test_order.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_order_create_limit` | 创建限价订单 | 订单创建成功 |
| `test_order_create_market` | 创建市价订单 | 订单创建成功 |
| `test_order_create_idempotent` | 订单幂等性 | 重复提交返回相同订单 |
| `test_order_list` | 获取订单列表 | 返回订单列表 |
| `test_order_detail` | 获取订单详情 | 返回订单详细信息 |
| `test_order_cancel` | 撤销订单 | 订单撤销成功 |

### 4.6 风控接口 (test_risk.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_risk_rule_create` | 创建风控规则 | 规则创建成功 |
| `test_risk_rule_list` | 获取规则列表 | 返回规则列表 |
| `test_risk_rule_update` | 更新规则（乐观锁） | 规则更新成功 |
| `test_risk_rule_enable_disable` | 启用/禁用规则 | 状态切换成功 |
| `test_risk_order_check` | 订单风控检查 | 返回检查结果 |
| `test_risk_monitor` | 风险监控面板 | 返回监控数据 |

### 4.7 账户接口 (test_account.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_create_account_success` | 创建账户成功 | 返回账户ID |
| `test_create_account_missing_fields` | 缺少必填字段 | 返回400错误 |
| `test_list_accounts` | 获取账户列表 | 返回列表 |
| `test_get_account_detail` | 获取账户详情 | 返回详细信息 |
| `test_update_account` | 更新账户 | 更新成功 |
| `test_delete_account` | 删除账户（软删除） | 删除成功 |
| `test_sync_balance_success` | 同步余额 | 返回余额 |
| `test_sync_balance_account_not_found` | 账户不存在 | 返回404错误 |
| `test_sync_positions_success` | 同步持仓 | 返回持仓数据 |
| `test_account_equity_curve` | 获取资金曲线 | 返回曲线数据 |

### 4.8 配置接口 (test_config.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_data_sources_list` | 获取数据源列表 | 返回13个数据源 |
| `test_data_source_health_check` | 数据源健康检查 | 返回连接状态 |
| `test_data_source_enable_disable` | 启用/禁用数据源 | 状态切换成功 |
| `test_trading_interfaces_list` | 获取交易接口列表 | 返回8个接口 |
| `test_trading_interface_health_check` | 交易接口健康检查 | 返回连接状态 |
| `test_symbol_data_source` | 按品种获取/设置数据源 | 操作成功 |
| `test_symbol_trading_source` | 按品种获取/设置交易接口 | 操作成功 |
| `test_third_party_config` | 第三方配置CRUD | 全部成功 |

### 4.9 通知接口 (test_notification.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_unread_count` | 获取未读数量 | 返回数量 |
| `test_notification_list` | 获取通知列表 | 返回列表 |
| `test_mark_as_read` | 标记已读 | 标记成功 |
| `test_mark_all_read` | 全部标记已读 | 全部成功 |
| `test_notification_config_get` | 获取通知配置 | 返回配置 |
| `test_notification_config_update` | 更新通知配置 | 更新成功 |

### 4.10 因子接口 (test_factor.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_factor_list` | 获取因子列表 | 返回33个因子 |
| `test_factor_detail` | 获取因子详情 | 返回详情 |
| `test_factor_evaluate` | 因子评估 | 返回IC/IR/分组收益 |
| `test_factor_evaluate_insufficient_data` | 数据不足 | 正确处理 |
| `test_factor_custom_register` | 注册自定义因子 | 注册成功 |

### 4.11 审计接口 (test_audit.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_audit_logs_list` | 获取审计日志列表 | 返回日志列表 |
| `test_audit_logs_filter_by_user` | 按用户筛选 | 返回指定用户日志 |
| `test_audit_logs_filter_by_action` | 按操作类型筛选 | 返回指定操作日志 |
| `test_audit_logs_filter_by_date_range` | 按日期范围筛选 | 返回指定范围日志 |
| `test_audit_logs_filter_by_status` | 按状态筛选 | 返回指定状态日志 |
| `test_audit_log_detail` | 获取审计日志详情 | 返回日志详情 |
| `test_audit_log_export_csv` | 导出为CSV | 返回CSV文件 |
| `test_audit_log_export_json` | 导出为JSON | 返回JSON文件 |

### 4.12 健康检查接口 (test_health.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_health_check` | 系统整体健康检查 | 返回系统状态 |
| `test_component_status` | 获取组件状态 | 返回详细组件状态 |
| `test_database_health` | 数据库健康检查 | 返回数据库连接状态 |
| `test_data_sources_health` | 数据源健康检查 | 返回所有数据源状态 |
| `test_trading_interfaces_health` | 交易接口健康检查 | 返回所有交易接口状态 |
| `test_health_check_unauthorized` | 未授权访问 | 返回401错误 |

### 4.13 优化接口 (test_optimizer.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_run_optimization` | 执行参数优化 | 返回优化结果 |
| `test_optimization_history` | 获取优化历史 | 返回历史记录 |
| `test_optimization_history_filter_by_symbol` | 按品种筛选历史 | 返回指定品种历史 |
| `test_portfolio_optimize_max_sharpe` | 最大夏普组合优化 | 返回最优权重 |
| `test_portfolio_optimize_min_volatility` | 最小波动组合优化 | 返回最优权重 |
| `test_portfolio_optimize_max_return` | 最大收益组合优化 | 返回最优权重 |

### 4.14 归因接口 (test_attribution.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_attribution_report` | 获取完整归因报告 | 返回完整归因数据 |
| `test_attribution_by_symbol` | 按品种归因 | 返回各品种归因数据 |
| `test_attribution_by_signal_type` | 按信号类型归因 | 返回各信号类型归因数据 |
| `test_attribution_by_direction` | 按多空方向归因 | 返回多头/空头归因数据 |
| `test_brinson_attribution` | Brinson归因分析 | 返回三维归因结果 |

### 4.15 报告接口 (test_report.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_generate_strategy_report` | 生成策略绩效报告 | 返回报告数据 |
| `test_generate_portfolio_report` | 生成投资组合报告 | 返回报告数据 |
| `test_generate_attribution_report` | 生成归因分析报告 | 返回报告数据 |
| `test_generate_risk_report` | 生成风险分析报告 | 返回报告数据 |
| `test_report_list` | 获取报告列表 | 返回报告列表 |
| `test_report_list_filter_by_type` | 按类型筛选报告 | 返回指定类型报告 |
| `test_download_report` | 下载报告 | 返回报告文件 |
| `test_create_schedule_report` | 创建定时报告 | 返回定时任务ID |
| `test_list_schedules` | 获取定时报告列表 | 返回定时任务列表 |

### 4.16 自定义策略接口 (test_custom_strategy.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_save_strategy` | 保存自定义策略 | 返回策略ID |
| `test_save_strategy_dangerous_code` | 危险代码拦截 | 返回400错误 |
| `test_save_strategy_syntax_error` | 语法错误捕获 | 返回错误信息 |
| `test_list_custom_strategies` | 获取自定义策略列表 | 返回策略列表 |
| `test_get_strategy_detail` | 获取策略源码 | 返回策略详情 |
| `test_verify_strategy` | 验证策略语法 | 返回验证结果 |
| `test_verify_invalid_strategy` | 验证无效策略 | 返回验证失败 |
| `test_deploy_strategy` | 部署策略 | 返回部署成功 |
| `test_undeploy_strategy` | 卸载策略 | 返回卸载成功 |
| `test_delete_custom_strategy` | 删除自定义策略 | 删除成功 |

### 4.17 API集成测试 (test_api_integration.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_full_api_workflow` | 完整API工作流 | 所有步骤成功 |
| `test_api_error_handling` | API错误处理 | 正确返回错误信息 |
| `test_api_pagination` | API分页功能 | 正确返回分页数据 |
| `test_api_rate_limit` | API限流 | 大量请求后返回429 |


## 第五章：单元测试

### 5.1 数据模型测试 (test_models.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_order_status_transitions` | 订单状态转换 | 状态正确切换 |
| `test_order_remaining_quantity` | 剩余数量计算 | 计算正确 |
| `test_position_pnl_calculation` | 盈亏计算 | 计算正确 |
| `test_account_type_properties` | 账户类型判断 | 判断正确 |
| `test_signal_type_mapping` | 信号类型映射 | 映射正确 |
| `test_signal_action_validation` | 信号动作验证 | 验证正确 |

### 5.2 存储层测试 (test_storage.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_database_connection` | 数据库连接 | 连接成功 |
| `test_table_creation` | 表创建 | 所有表创建 |
| `test_crud_operations` | CRUD操作 | 全部成功 |
| `test_optimistic_lock` | 乐观锁 | 并发控制正确 |
| `test_transaction_rollback` | 事务回滚 | 异常时回滚 |
| `test_multi_tenant_isolation` | 多租户隔离 | 数据隔离 |

### 5.3 工具函数测试 (test_utils.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_to_json_serializable_datetime` | datetime转换为ISO格式 | 格式正确 |
| `test_to_json_serializable_dataframe` | DataFrame转换为记录列表 | 转换正确 |
| `test_safe_divide_normal` | 正常除法 | 计算结果正确 |
| `test_safe_divide_by_zero` | 除以零返回默认值 | 返回默认值 |
| `test_calculate_drawdown_normal` | 最大回撤计算 | 计算正确 |
| `test_calculate_sharpe_ratio_normal` | 夏普比率计算 | 计算正确 |

### 5.4 安全模块测试 (test_security.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_aes_encryption_decryption` | AES加密解密往返 | 正确往返 |
| `test_encrypt_empty_string` | 加密空字符串 | 返回空 |
| `test_encrypt_decrypt_special_characters` | 特殊字符加密 | 正确往返 |
| `test_encrypt_dict` | 字典整体加密 | 全部加密 |
| `test_decrypt_failure` | 解密失败 | 抛出异常 |
| `test_encrypt_dict_with_list` | 包含列表的字典加密 | 全部加密 |
| `test_re_encrypt` | 密钥轮换重新加密 | 新密钥可解密 |
| `test_generate_key` | 生成随机密钥 | 返回有效密钥 |

### 5.5 信号检测器测试 (test_signal_detector.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_detect_top_reversal_day` | 顶部反转信号日 | 正确检测 |
| `test_detect_bottom_reversal_day` | 底部反转信号日 | 正确检测 |
| `test_detect_double_bottom` | 双底形态 | 正确检测 |
| `test_detect_breakout` | 突破老顶 | 正确检测 |
| `test_detect_exhaustion_gap` | 衰竭缺口 | 正确检测 |
| `test_analyze_signal_priority` | 信号优先级 | 按优先级返回 |

### 5.6 风险计算器测试 (test_risk_calculator.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_var_historical` | VaR历史模拟法 | 计算正确 |
| `test_var_parametric` | VaR参数法 | 计算正确 |
| `test_cvar` | CVaR计算 | 计算正确 |
| `test_sortino_ratio` | 索提诺比率 | 计算正确 |
| `test_calmar_ratio` | 卡玛比率 | 计算正确 |
| `test_win_loss_ratio` | 盈亏分布 | 统计正确 |

### 5.7 因子引擎测试 (test_factor_engine.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_factor_registry` | 因子注册 | 注册成功 |
| `test_factor_calculation` | 因子计算 | 计算正确 |
| `test_batch_calculation` | 批量计算 | 全部成功 |
| `test_factor_standardization_zscore` | Z-score标准化 | 标准化正确 |
| `test_factor_standardization_minmax` | Min-Max标准化 | 标准化正确 |
| `test_factor_cache` | 因子缓存 | 缓存生效 |
| `test_builtin_factors_count` | 内置因子数量 | 33个 |

### 5.8 通知网关测试 (test_notification_gateway.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_register_notifier` | 注册通知渠道 | 注册成功 |
| `test_get_all_notifiers` | 获取所有渠道 | 返回渠道列表 |
| `test_send_notification` | 发送通知 | 发送成功 |
| `test_send_notification_no_config` | 无配置发送 | 返回失败 |
| `test_get_user_config_default` | 获取默认配置 | 返回默认配置 |
| `test_event_listener_on_order_filled` | 订单成交事件 | 触发通知 |

### 5.9 策略组合测试 (test_strategy_ensemble.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_parallel_mode` | 并行模式 | 加权综合 |
| `test_parallel_mode_with_weights` | 带权重的并行模式 | 正确加权 |
| `test_voting_mode` | 投票模式 | 多数一致 |
| `test_voting_mode_tie` | 投票模式平局 | 返回None |
| `test_master_slave_mode` | 主从模式 | 主策略定方向 |
| `test_hierarchical_mode` | 分层组合 | 按市场状态选择 |


## 第六章：数据源适配器测试

### 6.1 数据源总览

| 数据源 | 测试文件 | 用例数 | 覆盖功能 |
|--------|----------|:------:|----------|
| 模拟数据源 | test_simulated_adapter.py | 8 | 合规/原始模式、17种周期、实时行情 |
| TqSdk | test_tqsdk_adapter.py | 9 | 认证、模拟/实盘、历史/实时 |
| XTQuant | test_xtquant_adapter.py | 6 | 账号认证、历史/实时 |
| CTP | test_ctp_adapter.py | 7 | 多版本、订阅、健康检查 |
| MyQuant | test_myquant_adapter.py | 6 | Token认证、历史/实时 |
| JoinQuant | test_joinquant_adapter.py | 7 | 用户名认证、历史K线 |
| RiceQuant | test_ricequant_adapter.py | 7 | License认证、历史/实时 |
| Tushare | test_tushare_adapter.py | 6 | Token认证、股票/期货K线 |
| AKShare | test_akshare_adapter.py | 5 | 无认证、股票/期货/实时 |
| TickFlow | test_tickflow_adapter.py | 7 | API Key、免费/完整模式 |
| 老虎证券 | test_tiger_adapter.py | 7 | 私钥认证、历史/实时 |
| 富途证券 | test_futu_adapter.py | 6 | 客户端认证、历史/实时 |
| 盈透证券 | test_ib_adapter.py | 5 | 网关认证、历史/实时 |
| 宽睿OES | test_oes_adapter.py | 6 | Socket直连、实时行情 |
| 数据源工厂 | test_factory.py | 6 | 懒加载、路由、回退 |
| 数据源注册表 | test_data_source_registry.py | 4 | 完整性、唯一性、市场覆盖 |

### 6.2 模拟数据源 (test_simulated_adapter.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_get_history_compliant_mode` | 合规模式K线 | 返回仿真数据 |
| `test_get_history_original_mode` | 原始模式K线 | 返回原始数据 |
| `test_get_history_all_periods` | 所有周期 | 全部支持 |
| `test_get_history_stock_symbol` | 股票品种 | 返回数据 |
| `test_get_history_with_fields_filter` | 字段过滤 | 只返回指定字段 |
| `test_get_full_tick` | 实时行情 | 返回行情 |
| `test_check_health` | 健康检查 | 始终健康 |
| `test_compliant_data_irreversible` | 合规不可逆 | 无法还原原始 |

### 6.3 TqSdk 数据源 (test_tqsdk_adapter.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_init_without_credentials` | 无凭证初始化 | 初始化成功 |
| `test_init_with_credentials` | 带凭证初始化 | 凭证匹配 |
| `test_sim_mode_default` | 默认模拟模式 | 模拟模式 |
| `test_real_mode` | 实盘模式 | 实盘模式 |
| `test_tqsdk_not_available` | 依赖缺失 | 抛出异常 |
| `test_ensure_connected_success` | 连接成功 | 连接建立 |
| `test_ensure_connected_auth_failure` | 认证失败 | 抛出异常 |
| `test_get_history` | 历史K线 | 返回数据 |
| `test_get_full_tick` | 实时行情 | 返回行情 |

### 6.4 CTP 数据源 (test_ctp_adapter.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_init_without_config` | 无配置初始化 | 初始化成功 |
| `test_init_with_config` | 带配置初始化 | 配置匹配 |
| `test_version_detection` | 版本检测 | 自动选择 |
| `test_force_version` | 强制版本 | 使用指定版本 |
| `test_ctp_not_available` | 依赖缺失 | 抛出异常 |
| `test_get_history_returns_empty` | 历史数据 | 返回空 |
| `test_subscribe` | 订阅行情 | 订阅成功 |


## 第七章：交易执行器测试

### 7.1 执行器总览

| 执行器 | 测试文件 | 用例数 | 覆盖功能 |
|--------|----------|:------:|----------|
| TqSdkExecutor | test_tqsdk_executor.py | 6 | 认证、限价/市价单、撤单、持仓 |
| CTPExecutor | test_ctp_executor.py | 6 | 多版本、穿透式、下单、撤单、资金 |
| XtQuantExecutor | test_xtquant_executor.py | 6 | 账号认证、下单、撤单、持仓 |
| MyQuantExecutor | test_myquant_executor.py | 7 | Token认证、下单、撤单、持仓 |
| TigerExecutor | test_tiger_executor.py | 5 | 私钥认证、下单、撤单、持仓 |
| FutuExecutor | test_futu_executor.py | 5 | 客户端认证、下单、撤单、持仓 |
| IBExecutor | test_ib_executor.py | 5 | 网关认证、下单、撤单、持仓 |
| OESExecutor | test_oes_executor.py | 5 | Socket直连、下单、撤单、持仓 |
| ExecutorFactory | test_executor_factory.py | 4 | 懒加载、路由、配置集成 |

### 7.2 TqSdk 执行器 (test_tqsdk_executor.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_init_without_credentials` | 无凭证初始化 | 初始化成功 |
| `test_init_with_credentials` | 带凭证初始化 | 凭证匹配 |
| `test_order_stock_limit` | 限价单 | 下单成功 |
| `test_order_stock_market` | 市价单 | 下单成功 |
| `test_cancel_order` | 撤单 | 撤单成功 |
| `test_get_positions` | 获取持仓 | 返回持仓 |

### 7.3 CTP 执行器 (test_ctp_executor.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_init_with_config` | 带配置初始化 | 配置匹配 |
| `test_version_detection` | 版本检测 | 自动选择 |
| `test_penetration_mode` | 穿透式监管 | 配置正确 |
| `test_order_stock` | 下单 | 下单成功 |
| `test_cancel_order` | 撤单 | 撤单成功 |
| `test_get_account_info` | 获取资金 | 返回资金 |


## 第八章：集成测试

### 8.1 端到端交易测试 (test_end_to_end_trading.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_complete_trading_workflow` | 完整交易流程 | 全部成功 |

### 8.2 回测→部署测试 (test_backtest_to_deploy.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_backtest_to_deploy_workflow` | 回测到部署完整链路 | 全部成功 |

### 8.3 数据源切换测试 (test_data_source_switch.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_switch_data_source` | 切换数据源 | 切换成功 |
| `test_fallback_on_failure` | 故障回退 | 自动回退 |
| `test_config_persistence` | 配置持久化 | 配置保存 |

### 8.4 执行器切换测试 (test_executor_switch.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_switch_executor` | 切换执行器 | 切换成功 |
| `test_executor_routing` | 按品种路由 | 正确路由 |

### 8.5 多租户测试 (test_multi_tenant.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_user_isolation` | 用户数据隔离 | 数据隔离 |
| `test_cross_user_access_denied` | 跨用户访问 | 被拒绝 |

### 8.6 信号→订单测试 (test_signal_to_order.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_signal_to_order_workflow` | 信号→订单完整流程 | 全部成功 |

### 8.7 完整工作流测试 (test_full_workflow.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_full_workflow` | 端到端全流程 | 全部成功 |


## 第九章：安全测试

### 9.1 SQL注入测试 (test_sql_injection.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_sql_injection_in_search` | 搜索接口注入 | 被拦截 |
| `test_sql_injection_in_order_create` | 订单创建注入 | 被拦截 |
| `test_sql_injection_in_custom_strategy` | 自定义策略注入 | 被拦截 |

### 9.2 XSS测试 (test_xss.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_xss_in_search` | 搜索接口XSS | 被过滤 |
| `test_xss_in_strategy_name` | 策略名称XSS | 被过滤 |
| `test_xss_in_order_comment` | 订单备注XSS | 被过滤 |
| `test_reflected_xss_prevention` | 反射型XSS | 被防护 |

### 9.3 权限绕过测试 (test_permission_bypass.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_unauthorized_access` | 未授权访问 | 返回401/403 |
| `test_cross_user_access` | 跨用户访问 | 被拒绝 |
| `test_permission_check_on_sensitive_operations` | 敏感操作权限 | 权限校验 |
| `test_role_based_access` | 角色权限 | 正确控制 |

### 9.4 限流测试 (test_rate_limit.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_api_rate_limit` | API限流 | 超过限制返回429 |
| `test_login_rate_limit` | 登录限流 | 频繁失败触发限流 |
| `test_global_rate_limit` | 全局限流 | 超过限制返回429 |

### 9.5 加密测试 (test_encryption.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_aes_gcm_authentication` | AES-GCM认证 | 篡改数据解密失败 |
| `test_key_derivation_strength` | 密钥派生强度 | 不同密钥派生结果不同 |
| `test_encryption_non_deterministic` | 加密非确定性 | 两次加密结果不同 |
| `test_encryption_algorithm_security` | 加密算法安全性 | 使用AES-256-GCM |
| `test_key_rotation_security` | 密钥轮换安全 | 旧密钥无法解密 |

### 9.6 认证安全测试 (test_authentication.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_token_validation` | Token验证 | 无效Token被拒绝 |
| `test_token_expired` | Token过期 | 过期Token被拒绝 |
| `test_refresh_token` | Token刷新 | 返回新Token |
| `test_brute_force_protection` | 暴力破解防护 | 频繁失败触发限流 |
| `test_csrf_protection` | CSRF防护 | HttpOnly Cookie |


## 第十章：性能测试

### 10.1 API性能测试 (test_api_performance.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_api_response_time` | API响应时间 | P95 < 500ms |
| `test_concurrent_requests` | 并发请求 | 全部成功 |
| `test_backtest_performance` | 回测性能 | < 10s |
| `test_kline_data_performance` | K线查询性能 | < 200ms |

### 10.2 回测性能测试 (test_backtest_performance.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_vectorbt_performance` | VectorBT回测 | < 30s |
| `test_event_driven_performance` | 事件驱动回测 | < 60s |
| `test_portfolio_backtest_performance` | 组合回测 | < 30s |

### 10.3 WebSocket吞吐量测试 (test_websocket_throughput.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_websocket_message_rate` | 消息速率 | > 100 msg/s |
| `test_websocket_multi_subscribe` | 多品种订阅 | 全部正常 |

### 10.4 并发用户测试 (test_concurrent_users.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_10_concurrent_users` | 10并发用户 | 全部成功 |
| `test_50_concurrent_users` | 50并发用户 | 大部分成功 |
| `test_100_concurrent_users` | 100并发用户 | 大部分成功 |

### 10.5 数据库性能测试 (test_database_performance.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_database_query_performance` | 查询性能 | < 500ms |
| `test_database_write_performance` | 写入性能 | < 500ms |
| `test_database_migration_performance` | 迁移性能 | < 10s |
| `test_concurrent_database_reads` | 并发读取 | 全部成功 |


## 第十一章：CLI 测试

### 11.1 后端脚本测试 (test_agiquant.sh)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_info_command` | info命令 | 显示信息 |
| `test_status_command` | status命令 | 显示状态 |
| `test_logs_command` | logs命令 | 显示日志 |
| `test_help_display` | 帮助信息 | 显示帮助 |
| `test_invalid_command` | 无效命令 | 报错退出 |

### 11.2 前端脚本测试 (test_web.sh)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_help_display` | 帮助信息 | 显示帮助 |
| `test_status_command` | status命令 | 显示状态 |
| `test_logs_command` | logs命令 | 显示日志 |
| `test_invalid_command` | 无效命令 | 报错退出 |
| `test_install_command` | install命令 | 命令可用 |

### 11.3 数据库初始化测试 (test_init_db.py)

| 测试用例 | 功能说明 | 预期结果 |
|----------|----------|----------|
| `test_script_exists` | 脚本存在 | 文件存在 |
| `test_script_execution` | 脚本执行 | 执行成功 |
| `test_table_creation` | 表创建 | 所有表创建 |
| `test_repeat_execution` | 重复执行 | 不报错 |
| `test_cleanup` | 清理 | 成功 |

### 11.4 其他CLI测试

| 测试文件 | 功能说明 |
|----------|----------|
| test_backup.sh | 备份脚本：备份/恢复/清理 |
| test_import_config.sh | 配置导入：导入/验证/回退 |
| test_health_check.sh | 健康检查：整体/组件/数据库 |
| test_full_workflow.sh | 完整工作流：所有脚本组合 |
| test_cleanup.sh | 清理脚本：清理/重置/验证 |


## 第十二章：测试运行指南

### 12.1 环境准备

```bash
# 1. 安装测试依赖
pip install -r test/requirements-test.txt

# 2. 设置测试环境变量
export DATABASE_URL="sqlite:///test/test.db"
export AITRADING_MASTER_KEY="test_master_key"
```

### 12.2 运行所有测试

```bash
# 运行所有测试
python test/run_all_tests.py
python test/run_complete_tests.py

# 运行所有测试并生成覆盖率报告
python test/run_all_tests.py --coverage

# 运行所有测试并详细输出
python test/run_all_tests.py --verbose
```

### 12.3 运行特定测试

```bash
# 只运行API测试
python test/run_api_tests.py

# 只运行单元测试
python test/run_unit_tests.py

# 只运行数据源测试
python test/run_data_source_tests.py

# 只运行执行器测试
python test/run_executor_tests.py

# 只运行集成测试
python test/run_integration_tests.py

# 只运行安全测试
python test/run_security_tests.py

# 只运行性能测试
python test/run_performance_tests.py

# 只运行CLI测试
python test/run_cli_tests.py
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


## 第十三章：测试执行优先级

### P0 - 核心功能测试 (必须全部通过)

| 优先级 | 测试类别 | 文件 | 说明 |
|:------:|----------|------|------|
| P0 | API-认证 | test_auth.py | 登录是系统入口 |
| P0 | API-行情 | test_market.py | 行情是交易基础 |
| P0 | API-策略 | test_strategy.py | 策略是核心功能 |
| P0 | API-订单 | test_order.py | 订单是交易执行 |
| P0 | CLI | test_init_db.py | 数据库初始化 |
| P0 | 单元 | test_storage.py | 存储层基础 |

### P1 - 重要功能测试

| 优先级 | 测试类别 | 文件 | 说明 |
|:------:|----------|------|------|
| P1 | API-回测 | test_backtest.py | 回测验证策略 |
| P1 | API-风控 | test_risk.py | 风控保护系统 |
| P1 | API-账户 | test_account.py | 账户管理 |
| P1 | 数据源 | test_simulated_adapter.py | 模拟数据源 |
| P1 | 集成 | test_end_to_end_trading.py | 端到端流程 |
| P1 | 安全 | test_permission_bypass.py | 权限安全 |

### P2 - 增强功能测试

| 优先级 | 测试类别 | 文件 | 说明 |
|:------:|----------|------|------|
| P2 | API-配置 | test_config.py | 配置管理 |
| P2 | API-因子 | test_factor.py | 因子库 |
| P2 | API-通知 | test_notification.py | 通知系统 |
| P2 | 执行器 | test_tqsdk_executor.py | 交易执行 |
| P2 | 性能 | test_api_performance.py | 性能测试 |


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


## 第十五章：版本记录

| 版本 | 日期 | 说明 |
|------|------|------|
| V1.0 | 2026-06-25 | 初始版本，合并测试目录结构和测试说明文档 |
| V2.0 | 2026-06-25 | 更新：补充所有缺失测试文件，完善用例说明 |
| V2.1 | 2026-06-26 | 文档格式优化，版本号同步 |


**文档结束**
