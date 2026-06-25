# AgiQuant 完整测试目录结构

## 一、目录总览

```
test/
├── __init__.py                          # 测试包初始化
├── conftest.py                          # pytest 配置和 fixtures (完整)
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
│
├── api/                                 # API 接口测试 (20个文件)
│   ├── __init__.py
│   ├── test_auth.py                     # 认证接口 (9个用例)
│   ├── test_market.py                   # 行情接口 (10个用例)
│   ├── test_strategy.py                 # 策略接口 (9个用例)
│   ├── test_backtest.py                 # 回测接口 (6个用例)
│   ├── test_order.py                    # 订单接口 (6个用例)
│   ├── test_risk.py                     # 风控接口 (6个用例)
│   ├── test_account.py                  # 账户接口 (12个用例)
│   ├── test_portfolio.py                # 投资组合接口 (5个用例)
│   ├── test_config.py                   # 配置接口 (10个用例)
│   ├── test_notification.py             # 通知接口 (6个用例)
│   ├── test_factor.py                   # 因子接口 (6个用例)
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
│   ├── test_storage.py                  # 存储层 (7个用例)
│   ├── test_utils.py                    # 工具函数 (6个用例)
│   ├── test_security.py                 # 安全模块 (6个用例)
│   ├── test_signal_detector.py          # 信号检测器 (6个用例)
│   ├── test_risk_calculator.py          # 风险计算器 (6个用例)
│   ├── test_factor_engine.py            # 因子引擎 (6个用例)
│   ├── test_notification_gateway.py     # 通知网关 (5个用例)
│   └── test_strategy_ensemble.py        # 策略组合 (5个用例)
│
├── unit/data_sources/                   # 数据源适配器测试 (14个文件)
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
│   ├── test_tickflow_adapter.py         # TickFlow (5个用例)
│   ├── test_tiger_adapter.py            # 老虎证券 (5个用例)
│   ├── test_futu_adapter.py             # 富途证券 (5个用例)
│   ├── test_ib_adapter.py               # 盈透证券 (5个用例)
│   └── test_oes_adapter.py              # 宽睿OES (5个用例)
│
├── unit/executors/                      # 交易执行器测试 (9个文件)
│   ├── __init__.py
│   ├── test_tqsdk_executor.py           # TqSdk执行器 (7个用例)
│   ├── test_ctp_executor.py             # CTP执行器 (7个用例)
│   ├── test_xtquant_executor.py         # XTQuant执行器 (5个用例)
│   ├── test_myquant_executor.py         # MyQuant执行器 (5个用例)
│   ├── test_tiger_executor.py           # 老虎证券执行器 (5个用例)
│   ├── test_futu_executor.py            # 富途证券执行器 (5个用例)
│   ├── test_ib_executor.py              # 盈透证券执行器 (5个用例)
│   ├── test_oes_executor.py             # 宽睿OES执行器 (5个用例)
│   └── test_executor_factory.py         # 执行器工厂 (4个用例)
│
├── integration/                         # 集成测试 (8个文件)
│   ├── __init__.py
│   ├── test_end_to_end_trading.py       # 端到端交易 (4个用例)
│   ├── test_backtest_to_deploy.py       # 回测→部署 (3个用例)
│   ├── test_data_source_switch.py       # 数据源切换 (3个用例)
│   ├── test_executor_switch.py          # 执行器切换 (3个用例)
│   ├── test_websocket_reconnect.py      # WebSocket重连 (2个用例)
│   ├── test_multi_tenant.py             # 多租户隔离 (3个用例)
│   ├── test_signal_to_order.py          # 信号→订单流程 (3个用例)
│   └── test_full_workflow.py            # 完整工作流 (2个用例)
│
├── security/                            # 安全测试 (6个文件)
│   ├── __init__.py
│   ├── test_sql_injection.py            # SQL注入 (5个用例)
│   ├── test_xss.py                      # XSS (4个用例)
│   ├── test_permission_bypass.py        # 权限绕过 (5个用例)
│   ├── test_rate_limit.py               # 限流 (4个用例)
│   ├── test_encryption.py               # 加密 (5个用例)
│   └── test_authentication.py           # 认证安全 (4个用例)
│
├── performance/                         # 性能测试 (5个文件)
│   ├── __init__.py
│   ├── test_api_performance.py          # API性能 (5个用例)
│   ├── test_backtest_performance.py     # 回测性能 (3个用例)
│   ├── test_websocket_throughput.py     # WebSocket吞吐量 (3个用例)
│   ├── test_concurrent_users.py         # 并发用户 (3个用例)
│   └── test_database_performance.py     # 数据库性能 (3个用例)
│
├── cli/                                 # CLI测试 (10个文件)
│   ├── __init__.py
│   ├── test_agiquant.sh                 # 后端脚本 (7个用例)
│   ├── test_web.sh                      # 前端脚本 (6个用例)
│   ├── test_manage.sh                   # 管理脚本 (6个用例)
│   ├── test_verify.sh                   # 验证脚本 (4个用例)
│   ├── test_init_db.py                  # 数据库初始化 (6个用例)
│   ├── test_backup.sh                   # 备份脚本 (4个用例)
│   ├── test_import_config.sh            # 配置导入脚本 (4个用例)
│   ├── test_health_check.sh             # 健康检查脚本 (3个用例)
│   ├── test_full_workflow.sh            # 完整工作流 (2个用例)
│   └── test_cleanup.sh                  # 清理脚本 (3个用例)
│
├── frontend/                            # 前端测试 (Playwright) (12个文件)
│   ├── __init__.py
│   ├── playwright.config.ts             # Playwright配置
│   ├── test_login.spec.ts               # 登录 (6个用例)
│   ├── test_dashboard.spec.ts           # 仪表盘 (5个用例)
│   ├── test_market.spec.ts              # 行情中心 (7个用例)
│   ├── test_kline.spec.ts               # K线图 (5个用例)
│   ├── test_strategy.spec.ts            # 策略管理 (7个用例)
│   ├── test_backtest.spec.ts            # 回测分析 (6个用例)
│   ├── test_trading.spec.ts             # 交易 (7个用例)
│   ├── test_risk.spec.ts                # 风控 (6个用例)
│   ├── test_config.spec.ts              # 配置中心 (5个用例)
│   ├── test_account.spec.ts             # 账户管理 (5个用例)
│   ├── test_notification.spec.ts        # 消息通知 (4个用例)
│   └── test_permission.spec.ts          # 权限控制 (5个用例)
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
    │   └── report.html
    ├── junit/                           # JUnit XML报告
    │   └── junit.xml
    ├── coverage/                        # 覆盖率报告
    │   ├── index.html
    │   └── ...
    ├── performance/                     # 性能报告
    │   └── performance_report.json
    └── logs/                            # 测试日志
        └── test_run_YYYYMMDD.log
```


## 二、测试文件统计

| 类别 | 文件数 | 测试用例数 |
|------|:------:|:----------:|
| API接口测试 | 20 | 110+ |
| 单元测试 | 9 | 50+ |
| 数据源测试 | 14 | 80+ |
| 执行器测试 | 9 | 45+ |
| 集成测试 | 8 | 25+ |
| 安全测试 | 6 | 27+ |
| 性能测试 | 5 | 17+ |
| CLI测试 | 10 | 45+ |
| 前端测试 | 12 | 65+ |
| **总计** | **93** | **464+** |


## 三、各目录文件详细清单

### 3.1 API 测试 (api/)

```
api/
├── __init__.py
├── test_auth.py                         # 用户认证：登录/登出/刷新Token/修改密码/验证码
├── test_market.py                       # 行情：品种列表/搜索/统计/K线/Tick/分时图
├── test_strategy.py                     # 策略：列表/插件/状态/启动/停止/实例CRUD
├── test_backtest.py                     # 回测：任务创建/列表/详情/删除/报告/组合回测
├── test_order.py                        # 订单：限价单/市价单/幂等/列表/详情/撤单
├── test_risk.py                         # 风控：规则CRUD/启用禁用/检查/监控
├── test_account.py                      # 账户：CRUD/列表/同步余额/同步持仓/资金曲线
├── test_portfolio.py                    # 组合：概览/持仓/权益曲线/交易记录/刷新
├── test_config.py                       # 配置：数据源/交易接口/第三方配置
├── test_notification.py                 # 通知：未读数量/列表/标记已读/配置
├── test_factor.py                       # 因子：列表/详情/评估/自定义注册
├── test_export.py                       # 导出：JSON/Backtrader/vnpy/miniQMT/批量
├── test_audit.py                        # 审计：日志列表/详情/导出
├── test_health.py                       # 健康：整体检查/组件检查/数据库/数据源
├── test_optimizer.py                    # 优化：参数优化/组合优化/历史
├── test_attribution.py                  # 归因：报告/按品种/按信号/按方向/Brinson
├── test_report.py                       # 报告：生成/列表/下载/定时报告
├── test_custom_strategy.py              # 自定义策略：保存/验证/部署/卸载/列表/安全
├── test_websocket.py                    # WebSocket：连接/订阅/状态
└── test_api_integration.py              # API集成：完整流程测试
```

### 3.2 单元测试 (unit/)

```
unit/
├── test_models.py                       # 数据模型：Order/Position/Account/Signal
├── test_storage.py                      # 存储层：连接/表创建/CRUD/乐观锁/事务/多租户
├── test_utils.py                        # 工具：日志/代码转换/辅助函数/节假日
├── test_security.py                     # 安全：加密/解密/密钥派生/字典加密
├── test_signal_detector.py              # 信号检测：RDP/双底/突破/缺口/优先级
├── test_risk_calculator.py              # 风险计算：VaR/CVaR/索提诺/卡玛/盈亏分布
├── test_factor_engine.py                # 因子引擎：注册/计算/批量/标准化/缓存
├── test_notification_gateway.py         # 通知网关：发送/多渠道/配置/事件触发
└── test_strategy_ensemble.py            # 策略组合：并行/投票/主从/分层
```

### 3.3 数据源测试 (unit/data_sources/)

```
unit/data_sources/
├── test_simulated_adapter.py            # 模拟数据源：合规/原始/17种周期/实时行情
├── test_tqsdk_adapter.py                # TqSdk：认证/模拟/实盘/历史/实时/重连
├── test_xtquant_adapter.py              # XTQuant：账号/历史/实时/健康/重连
├── test_ctp_adapter.py                  # CTP：多版本/订阅/配置/健康
├── test_myquant_adapter.py              # MyQuant：Token/历史/实时/健康/重连
├── test_joinquant_adapter.py            # JoinQuant：用户名/历史/健康/重连
├── test_ricequant_adapter.py            # RiceQuant：License/历史/健康/重连
├── test_tushare_adapter.py              # Tushare：Token/股票/期货/日期范围
├── test_akshare_adapter.py              # AKShare：无认证/股票/期货/实时
├── test_tickflow_adapter.py             # TickFlow：API Key/历史/实时/健康
├── test_tiger_adapter.py                # 老虎证券：私钥/历史/实时/健康/重连
├── test_futu_adapter.py                 # 富途证券：客户端/历史/实时/健康/重连
├── test_ib_adapter.py                   # 盈透证券：网关/历史/实时/健康/重连
└── test_oes_adapter.py                  # 宽睿OES：Socket/实时/健康/重连
```

### 3.4 执行器测试 (unit/executors/)

```
unit/executors/
├── test_tqsdk_executor.py               # TqSdk执行器：认证/限价/市价/撤单/持仓
├── test_ctp_executor.py                 # CTP执行器：多版本/穿透式/下单/撤单/资金
├── test_xtquant_executor.py             # XTQuant执行器：账号/下单/撤单/持仓
├── test_myquant_executor.py             # MyQuant执行器：Token/下单/撤单/持仓
├── test_tiger_executor.py               # 老虎证券执行器：私钥/下单/撤单/持仓
├── test_futu_executor.py                # 富途证券执行器：客户端/下单/撤单/持仓
├── test_ib_executor.py                  # 盈透证券执行器：网关/下单/撤单/持仓
├── test_oes_executor.py                 # 宽睿OES执行器：Socket/下单/撤单/持仓
└── test_executor_factory.py             # 执行器工厂：懒加载/路由/配置/可用列表
```

### 3.5 集成测试 (integration/)

```
integration/
├── test_end_to_end_trading.py           # 端到端交易：创建实例→行情→激活→下单→持仓
├── test_backtest_to_deploy.py           # 回测→部署：回测→验证→部署→激活
├── test_data_source_switch.py           # 数据源切换：切换→故障回退→持久化
├── test_executor_switch.py              # 执行器切换：切换→路由→配置
├── test_websocket_reconnect.py          # WebSocket重连：断线→自动重连→恢复订阅
├── test_multi_tenant.py                 # 多租户：数据隔离→跨用户访问→公共数据
├── test_signal_to_order.py              # 信号→订单：信号生成→风控→下单→成交
└── test_full_workflow.py                # 完整工作流：端到端全流程
```

### 3.6 安全测试 (security/)

```
security/
├── test_sql_injection.py                # SQL注入：搜索/订单/自定义策略/参数
├── test_xss.py                          # XSS：输入/输出/反射/存储型
├── test_permission_bypass.py            # 权限绕过：未授权/跨用户/敏感操作/角色
├── test_rate_limit.py                   # 限流：API限流/登录限流/全局限流
├── test_encryption.py                   # 加密：AES/密钥派生/字典/失败处理
└── test_authentication.py               # 认证安全：Token验证/过期/刷新/暴力破解
```

### 3.7 性能测试 (performance/)

```
performance/
├── test_api_performance.py              # API性能：响应时间/并发/回测/K线
├── test_backtest_performance.py         # 回测性能：VectorBT/事件驱动/组合回测
├── test_websocket_throughput.py         # WebSocket吞吐量：消息速率/多品种
├── test_concurrent_users.py             # 并发用户：10/50/100并发
└── test_database_performance.py         # 数据库性能：查询/写入/迁移
```

### 3.8 CLI测试 (cli/)

```
cli/
├── test_agiquant.sh                     # 后端脚本：info/status/logs/start/stop/restart
├── test_web.sh                          # 前端脚本：start/stop/status/logs/build/install
├── test_manage.sh                       # 管理脚本：所有命令/所有服务
├── test_verify.sh                       # 验证脚本：所有检查项
├── test_init_db.py                      # 数据库初始化：执行/表创建/重复执行
├── test_backup.sh                       # 备份脚本：备份/恢复/清理
├── test_import_config.sh                # 配置导入：导入/验证/回退
├── test_health_check.sh                 # 健康检查：整体/组件/数据库
├── test_full_workflow.sh                # 完整工作流：所有脚本组合
└── test_cleanup.sh                      # 清理脚本：清理/重置/验证
```

### 3.9 前端测试 (frontend/)

```
frontend/
├── playwright.config.ts                 # Playwright配置
├── test_login.spec.ts                   # 登录：成功/失败/验证/记住我/登出
├── test_dashboard.spec.ts               # 仪表盘：统计卡片/图表/K线图/策略列表
├── test_market.spec.ts                  # 行情中心：列表/搜索/切换/自选/K线
├── test_kline.spec.ts                   # K线图：周期/指标/缩放/十字光标
├── test_strategy.spec.ts                # 策略管理：列表/筛选/启动/停止/详情/实例
├── test_backtest.spec.ts                # 回测分析：配置/执行/结果/报告/删除
├── test_trading.spec.ts                 # 交易：限价单/市价单/撤单/列表/筛选/详情
├── test_risk.spec.ts                    # 风控：监控/规则CRUD/启用禁用/熔断
├── test_config.spec.ts                  # 配置中心：数据源/交易接口/状态/健康检查
├── test_account.spec.ts                 # 账户管理：列表/创建/编辑/删除/同步
├── test_notification.spec.ts            # 消息通知：列表/已读/全部已读/配置
└── test_permission.spec.ts              # 权限控制：管理员/策略管理员/观察员
```


## 四、测试执行优先级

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
| P2 | 前端 | test_market.spec.ts | 前端功能 |


## 五、测试运行命令

```bash
# ==================== 运行所有测试 ====================
python test/run_all_tests.py

# ==================== 按优先级运行 ====================
# P0 核心测试
pytest test/api/test_auth.py test/api/test_market.py test/api/test_strategy.py \
       test/api/test_order.py test/cli/test_init_db.py test/unit/test_storage.py -m "p0"

# P1 重要测试
pytest test/api/test_backtest.py test/api/test_risk.py test/api/test_account.py \
       test/unit/data_sources/test_simulated_adapter.py \
       test/integration/test_end_to_end_trading.py -m "p1"

# P2 增强测试
pytest test/api/test_config.py test/api/test_factor.py test/api/test_notification.py \
       test/unit/executors/test_tqsdk_executor.py \
       test/performance/test_api_performance.py -m "p2"

# ==================== 按类别运行 ====================
python test/run_api_tests.py
python test/run_unit_tests.py
python test/run_data_source_tests.py
python test/run_executor_tests.py
python test/run_integration_tests.py
python test/run_security_tests.py
python test/run_performance_tests.py
python test/run_cli_tests.py

# ==================== 前端测试 ====================
npx playwright test test/frontend/

# ==================== 生成报告 ====================
# HTML报告
pytest test/ --html=test/reports/html/report.html

# 覆盖率报告
pytest test/ --cov=src --cov-report=html:test/reports/coverage

# JUnit XML报告
pytest test/ --junitxml=test/reports/junit/junit.xml
```


**文档结束**
