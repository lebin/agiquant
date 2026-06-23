# AgiQuant 工程目录与文件结构说明书

**版本**：V6.0
**更新日期**：2026年6月23日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0


## 第一章：工程概览

AgiQuant 是基于江恩（W.D. Gann）交易理论的AI量化交易系统。
本说明书详细描述了 V5.3.0 版本的完整工程目录结构与文件功能。

**工程根目录**：`agiquant/`

**技术栈总览**：
- **后端**：Python 3.12 + FastAPI + SQLAlchemy + SQLite/MariaDB
- **前端**：Vue 3 + TypeScript + Vite + Element Plus
- **AI模型**：scikit-learn + PyTorch LSTM + Kronos 金融大模型
- **回测引擎**：VectorBT + 事件驱动双引擎
- **数据库**：SQLite（开发）/ MariaDB（生产）

**核心能力**：
- 13个数据源适配器 + 8个交易执行器
- 20个内置江恩策略 + 在线自定义策略开发
- 33个内置因子（技术面17个 + 基本面16个）
- 17种K线周期（Tick ~ 年线）
- 6种风控规则 + 4级熔断机制
- 7种通知渠道（站内/企微/钉钉/邮件/短信/Webhook/Telegram）


## 第二章：根目录结构

```
agiquant/
│
├── src/                              # 源码根目录
│   ├── api/                          # API接口层（23个文件）
│   ├── config/                       # 配置层（5个文件）
│   ├── core/                         # 核心业务逻辑
│   ├── strategies/                   # ★ 策略实现（21个文件）
│   ├── model/                        # ★ Kronos AI模型（3个文件）
│   ├── web/                          # ★ Vue3前端（40+个文件）
│   ├── uni_app/                      # uni-app移动端
│   └── main.py                       # 应用入口
│
├── test/                             # 测试目录（4个文件）
├── sh/                               # 脚本目录（10个文件）
├── docs/                             # 文档目录（29个文件）
├── db/                               # 数据库脚本目录（2个文件）
├── data/                             # 运行时数据目录
├── requirements.txt                  # Python依赖清单
├── setup.py                          # 安装打包脚本
├── .env                              # 环境变量配置文件
├── .env.example                      # 环境变量配置模板
├── .gitignore                        # Git忽略规则
├── README.md                         # 项目说明
├── README.en.md                      # 项目说明（英文）
└── LICENSE                           # AGPL-3.0许可证
```


## 第三章：源码目录（src/）详细结构

### 3.1 API 层（src/api/）- 23个文件

```
src/api/
├── __init__.py                       # API层导出
├── v1_api.py                         # API v1路由聚合
├── auth_api.py                       # ★ 用户认证API（JWT+HttpOnly Cookie）
├── portfolio_api.py                  # 投资组合API
├── strategy_api.py                   # 策略管理API
├── strategy_instance_api.py          # ★ 策略实例管理API
├── custom_strategy_api.py            # ★ 自定义策略API（在线开发）
├── config_api.py                     # 配置管理API
├── config_status_api.py              # ★ 配置状态API（13数据源+8交易接口）
├── optimizer_api.py                  # 参数优化API
├── attribution_api.py                # 归因分析API
├── report_api.py                     # 报告生成API
├── backtest_api.py                   # 回测API
├── backtest_engine_api.py            # ★ 回测引擎API
├── symbol_api.py                     # 代码规范API
├── fee_api.py                        # 费用计算API
├── account_api.py                    # 账户管理API
├── market_api.py                     # ★ 市场行情API（17种K线周期）
├── ws_market_api.py                  # ★ WebSocket行情API
├── order_api.py                      # ★ 订单管理API
├── position_api.py                   # ★ 持仓管理API
├── risk_api.py                       # ★ 风险管理API（含熔断）
├── third_party_config_api.py         # 第三方配置API
├── notification_api.py               # ★ 消息通知API（站内/企微/钉钉/邮件/短信）
├── export_api.py                     # ★ 策略导出API（JSON/Backtrader/vnpy/miniQMT）
├── factor_api.py                     # ★ 因子库管理API
├── audit_api.py                      # ★ 审计日志API
├── health_api.py                     # ★ 系统健康检查API
└── dependencies.py                   # FastAPI依赖注入（含权限校验）
```


### 3.2 配置层（src/config/）- 5个文件

```
src/config/
├── __init__.py                       # 配置层导出
├── settings.py                       # 全局配置（环境变量）
├── trading_hours.py                  # 交易时段管理（含夜盘）
├── futures_config_manager.py         # 期货配置管理器（CSV加载）
├── fee_calculator.py                 # 费用计算器（股票+期货）
└── config_center.py                  # 配置中心（数据源/交易接口路由）
```


### 3.3 核心业务层（src/core/）

#### 3.3.1 数据源层（src/core/data/）- 18+个文件

```
src/core/data/
├── __init__.py                       # 数据源模块导出
├── base_data_source.py               # 数据源抽象基类
├── data_source_factory.py            # ★ 数据源工厂（懒加载）
├── data_source_health.py             # 数据源健康检查
├── builtin_adapter.py                # ★ 内置数据源适配器
├── tqsdk_adapter.py                  # TqSdk适配器（期货）
├── xtquant_adapter.py                # miniQMT适配器（股票）
├── ctp_adapter.py                    # CTP适配器（期货）
├── akshare_adapter.py                # AKShare适配器
├── tushare_adapter.py                # Tushare适配器
├── myquant_adapter.py                # 掘金量化适配器（gm token）
├── joinquant_adapter.py              # JoinQuant适配器
├── ricequant_adapter.py              # RiceQuant适配器
├── tickflow_adapter.py               # TickFlow适配器
├── tiger_adapter.py                  # 老虎证券适配器
├── futu_adapter.py                   # 富途证券适配器
├── ib_adapter.py                     # 盈透证券适配器
├── oes_adapter.py                    # 宽睿OES适配器
└── builtin_data/                     # ★ 内置数据模块
    ├── __init__.py
    ├── data_loader.py                # 本地K线加载
    ├── data_generator.py             # 模拟数据生成（支持17种周期）
    ├── data_writer.py                # CSV写入器
    ├── realtime_fetcher.py           # 新浪/腾讯实时行情
    └── realtime_simulator.py         # 实时行情模拟
```

#### 3.3.2 回测层（src/core/backtest/）- 9个文件

```
src/core/backtest/
├── __init__.py                       # 回测模块导出
├── vectorbt_runner.py                # VectorBT回测执行器
├── event_driven_engine.py            # 事件驱动回测引擎
├── portfolio_backtest.py             # ★ 组合回测引擎（多品种权重优化）
├── slippage_model.py                 # 动态滑点模型
├── backtest_compare.py               # 回测对比功能
├── data_loader.py                    # 回测数据加载器
├── bar_generator.py                  # ★ K线生成器（17种周期）
├── event_bus.py                      # 事件总线
├── order_executor.py                 # 订单执行器
└── position_manager.py               # 持仓管理器
```

#### 3.3.3 策略层（src/core/strategy/）- 11个文件

```
src/core/strategy/
├── __init__.py                       # 策略模块导出
├── base_strategy.py                  # 策略基类
├── signals.py                        # 信号检测器（RDP/双底/突破/缺口）
├── signal_confirmer.py               # ★ 信号确认器（含Kronos AI确认）
├── risk_manager.py                   # 风险管理器
├── daily_risk_manager.py             # 日内风控管理器
├── trade_engine.py                   # 交易引擎
├── auto_trader.py                    # 自动开仓引擎
├── strategy_manager.py               # 策略管理器
├── strategy_params.py                # 策略参数管理器
├── strategy_ensemble.py              # ★ 多策略组合运行器（并行/投票/主从）
├── plugin_loader.py                  # 策略插件加载器（热加载）
├── hot_loader.py                     # ★ 热部署加载器（自定义策略）
└── plugin_manager.py                 # 策略插件管理器
```

#### 3.3.4 执行层（src/core/execution/）- 13个文件

```
src/core/execution/
├── __init__.py                       # 执行模块导出
├── base_executor.py                  # 执行器抽象基类
├── executor_factory.py               # ★ 执行器工厂（懒加载）
├── order_monitor.py                  # 订单监控器（超时撤单重发）
├── batch_order_executor.py           # 批量订单执行器
├── tqsdk_executor.py                 # TqSdk执行器（期货）
├── ctp_executor.py                   # CTP执行器（期货）
├── xtquant_executor.py               # miniQMT执行器（股票）
├── myquant_executor.py               # 掘金量化执行器（gm token）
├── tiger_executor.py                 # 老虎证券执行器
├── futu_executor.py                  # 富途证券执行器
├── ib_executor.py                    # 盈透证券执行器
└── oes_executor.py                   # 宽睿OES执行器
```

#### 3.3.5 分析层（src/core/analysis/）- 6个文件

```
src/core/analysis/
├── __init__.py                       # 分析模块导出
├── portfolio_manager.py              # 投资组合管理器
├── performance_attribution.py        # 绩效归因分析
├── report_generator.py               # ★ 报告生成器（专业级）
├── risk_metrics.py                   # ★ 高级风险指标（VaR/CVaR/索提诺/卡玛）
├── brinson_attribution.py            # ★ Brinson归因模型
├── monthly_heatmap.py                # ★ 月度收益热力图
├── symbol_scanner.py                 # ★ 品种扫描器（多因子排名）
├── symbol_pool.py                    # ★ 品种池管理器
└── factor_evaluator.py               # ★ 因子评估器（IC/IR）
```

#### 3.3.6 优化层（src/core/optimizer/）- 2个文件

```
src/core/optimizer/
├── __init__.py                       # 优化模块导出
├── strategy_optimizer.py             # 策略参数优化器（Optuna）
└── portfolio_optimizer.py            # ★ 组合优化器（最大夏普/最小波动）
```

#### 3.3.7 AI层（src/core/ai/）- 5个文件

```
src/core/ai/
├── __init__.py                       # AI模块导出
├── base_ai_model.py                  # AI模型基类
├── sklearn_model.py                  # scikit-learn模型（默认）
├── lstm_model.py                     # PyTorch LSTM模型（可选）
└── kronos_adapter.py                 # ★ Kronos金融大模型适配器
```

#### 3.3.8 模型定义层（src/core/models/）- 4个文件

```
src/core/models/
├── __init__.py                       # 模型导出
├── order.py                          # 订单模型（OrderSide/OrderType/OrderStatus）
├── position.py                       # 持仓模型（PositionDirection）
├── account.py                        # 账户模型（AccountType/AccountStatus）
└── signal.py                         # 信号模型（SignalType/SignalAction）
```

#### 3.3.9 存储层（src/core/storage/）- 4个文件

```
src/core/storage/
├── __init__.py                       # 存储模块导出
├── database.py                       # ★ 数据库管理器（同步/异步）
└── orm/
    ├── __init__.py                   # ORM导出
    ├── models.py                     # ★ ORM表定义（15+张表）
    └── repository.py                 # ★ 数据仓库层
```

#### 3.3.10 通知层（src/core/notification/）- 7个文件

```
src/core/notification/
├── __init__.py                       # 通知模块导出
├── base_notifier.py                  # ★ 通知基类
├── notification_gateway.py           # ★ 通知网关（统一入口）
├── event_listener.py                 # ★ 事件监听器（自动触发通知）
├── notifiers/
│   ├── wecom_notifier.py             # ★ 企业微信机器人
│   ├── dingtalk_notifier.py          # ★ 钉钉机器人
│   ├── email_notifier.py             # ★ 邮件通知（SMTP）
│   └── sms_notifier.py               # ★ 短信通知（阿里云/腾讯云）
```

#### 3.3.11 因子层（src/core/factors/）- 4个文件

```
src/core/factors/
├── __init__.py                       # 因子模块导出
├── factor_registry.py                # ★ 因子注册中心（33个因子）
├── factor_engine.py                  # ★ 因子计算引擎（带缓存）
└── builtin_factors.py                # ★ 内置因子定义（技术面17+基本面16）
```

#### 3.3.12 沙箱层（src/core/sandbox/）- 2个文件

```
src/core/sandbox/
├── __init__.py                       # 沙箱模块导出
└── docker_sandbox.py                 # ★ Docker容器沙箱（策略隔离执行）
```

#### 3.3.13 安全层（src/core/security/）- 1个文件

```
src/core/security/
├── __init__.py                       # 安全模块导出
└── encryption.py                     # ★ AES-256-GCM加密管理器
```

#### 3.3.14 账户管理层（src/core/account/）- 1个文件

```
src/core/account/
├── __init__.py                       # 账户模块导出
└── account_manager.py                # 资金账号管理器
```

#### 3.3.15 工具层（src/core/utils/）- 7个文件

```
src/core/utils/
├── __init__.py                       # 工具模块导出
├── logger.py                         # 日志系统（含脱敏）
├── symbol_manager.py                 # 代码规范管理器
├── symbol_registry.py                # 品种注册表
├── helpers.py                        # 辅助函数
├── holiday_fetcher.py                # 节假日管理器
├── constants.py                      # 常量定义（含Frequency枚举17种周期）
└── rate_limit.py                     # ★ API限流器（滑动窗口）
```


### 3.4 策略实现（src/strategies/）- 21个文件

```
src/strategies/
├── __init__.py                       # 策略包初始化
├── s01_trend_follow.py               # S01 趋势跟随策略
├── s02_trend_reversal.py             # S02 趋势反转策略
├── s03_double_bottom.py              # S03 双底交易策略
├── s04_breakout.py                   # S04 突破策略
├── s05_rdp_top.py                    # S05 顶部反转策略
├── s06_rdp_bottom.py                 # S06 底部反转策略
├── s07_exhaustion_gap.py             # S07 衰竭缺口策略
├── s08_fifty_percent_retracement.py  # S08 50%回调策略
├── s09_volume_confirm.py             # S09 成交量确认策略
├── s10_gann_time_cycle.py            # S10 江恩时间周期策略
├── s11_gann_angles.py                # S11 江恩角度线策略
├── s12_single_bottom.py              # S12 单底买入策略
├── s13_triple_bottom.py              # S13 三底买入策略
├── s14_percentage_retracement.py     # S14 百分比买卖策略
├── s15_three_week_rule.py            # S15 三星期规则策略
├── s16_five_seven_point.py           # S16 5/7点规则策略
├── s17_new_high_low.py               # S17 新高/新低追市策略
├── s18_safest_entry.py               # S18 最安全买卖点策略
├── s19_fast_market.py                # S19 快速市场价位策略
├── s20_resonance.py                  # S20 波动法则/共振策略
└── custom/                           # ★ 用户自定义策略目录（热加载）
    └── （运行时生成）
```


### 3.5 Kronos AI模型（src/model/）- 3个文件

```
src/model/
├── __init__.py                       # 模型工厂注册
├── module.py                         # BSQuantizer/Transformer/注意力机制
└── kronos.py                         # KronosTokenizer/Kronos/KronosPredictor
```


### 3.6 Web前端（src/web/）- 40+个文件

```
src/web/
├── index.html                        # 入口HTML
├── package.json                      # Node.js依赖
├── vite.config.ts                    # Vite构建配置
├── tsconfig.json                     # TypeScript配置
├── tsconfig.node.json                # Node TypeScript配置
├── unocss.config.ts                  # UnoCSS配置
├── Dockerfile                        # Docker构建文件
├── nginx.conf.example                # Nginx配置示例
├── start.sh                          # 启动脚本
├── README.md                         # Web项目说明
├── ARCHITECTURE.md                   # 架构说明
├── COMPARISON.md                     # 新旧架构对比
├── DEPLOYMENT.md                     # 部署指南
├── INDEX.md                          # 索引文档
├── PROJECT_SUMMARY.md                # 项目总结
├── QUICKSTART.md                     # 快速开始
├── public/
│   └── favicon.ico                   # 网站图标
└── src/
    ├── main.ts                       # 应用入口
    ├── App.vue                       # 根组件
    ├── assets/
    │   ├── images/
    │   │   └── logo.svg              # 品牌Logo
    │   └── styles/
    │       └── index.scss            # 全局样式
    ├── router/
    │   └── index.ts                  # 路由配置
    ├── store/
    │   ├── index.ts                  # Pinia配置
    │   └── modules/
    │       ├── user.ts               # 用户状态
    │       ├── market.ts             # 行情状态
    │       ├── strategy.ts           # 策略状态
    │       ├── backtest.ts           # 回测状态
    │       ├── portfolio.ts          # 组合状态
    │       ├── order.ts              # 订单状态
    │       ├── risk.ts               # 风控状态
    │       ├── account.ts            # 账户状态
    │       ├── watchlist.ts          # 自选股状态
    │       └── notification.ts       # 通知状态
    ├── api/                          # ★ API封装（14个文件）
    │   ├── account.ts                # 账户API
    │   ├── attribution.ts            # 归因分析API
    │   ├── auth.ts                   # 认证API
    │   ├── backtest.ts               # 回测API
    │   ├── config.ts                 # 配置API
    │   ├── fee.ts                    # 费用API
    │   ├── optimizer.ts              # 优化API
    │   ├── portfolio.ts              # 组合API
    │   ├── report.ts                 # 报告API
    │   ├── risk.ts                   # 风控API
    │   ├── strategy.ts               # 策略API
    │   ├── symbol.ts                 # 品种API
    │   ├── trading.ts                # 交易API
    │   ├── notification.ts           # ★ 通知API
    │   ├── export.ts                 # ★ 策略导出API
    │   └── factor.ts                 # ★ 因子库API
    ├── views/                        # ★ 页面视图（17个页面）
    │   ├── login/
    │   │   └── index.vue             # 登录页
    │   ├── dashboard/
    │   │   └── index.vue             # 仪表盘
    │   ├── market/
    │   │   ├── index.vue             # 行情中心
    │   │   └── kline.vue             # K线图（17种周期）
    │   ├── strategy/
    │   │   ├── index.vue             # 策略管理
    │   │   ├── instances.vue         # 策略实例
    │   │   └── studio.vue            # ★ 策略工坊（Monaco Editor）
    │   ├── backtest/
    │   │   ├── index.vue             # 回测分析
    │   │   └── portfolio.vue         # ★ 组合回测
    │   ├── attribution/
    │   │   └── index.vue             # 归因分析
    │   ├── report/
    │   │   └── index.vue             # 报告中心
    │   ├── config/
    │   │   └── index.vue             # 配置中心
    │   ├── account/
    │   │   └── index.vue             # 账户管理
    │   ├── trading/
    │   │   └── orders.vue            # 订单管理
    │   ├── risk/
    │   │   ├── index.vue             # 风险控制
    │   │   └── circuit-breaker.vue   # ★ 熔断管理
    │   ├── portfolio/
    │   │   └── index.vue             # 投资组合
    │   ├── system/
    │   │   ├── index.vue             # 系统设置
    │   │   ├── users.vue             # ★ 用户管理
    │   │   ├── health.vue            # ★ 健康检查
    │   │   └── audit.vue             # ★ 审计日志
    │   ├── notification/
    │   │   └── index.vue             # ★ 消息中心
    │   └── factors/
    │       ├── index.vue             # ★ 因子库管理
    │       └── evaluate.vue          # ★ 因子评估
    ├── layout/
    │   └── index.vue                 # 主布局
    ├── components/                   # ★ 公共组件（9个）
    │   ├── Chart/
    │   │   ├── LineChart.vue         # 折线图
    │   │   ├── PieChart.vue          # 饼图
    │   │   ├── KlineChart.vue        # K线图
    │   │   └── MonthlyHeatmap.vue    # 月度热力图
    │   ├── Layout/
    │   │   ├── Sidebar.vue           # 侧边栏
    │   │   └── Header.vue            # 顶部导航
    │   └── Common/
    │       ├── StatCard.vue          # 统计卡片
    │       ├── Loading.vue           # 加载状态
    │       ├── Empty.vue             # 空状态
    │       └── NotificationBell.vue  # ★ 消息铃铛
    ├── composables/                  # ★ 可组合函数
    │   ├── useWebSocket.ts           # WebSocket管理
    │   ├── useIdempotent.ts          # 幂等性保障
    │   └── usePermission.ts          # 权限控制
    ├── directives/                   # ★ 自定义指令
    │   └── permission.ts             # v-permission 权限指令
    ├── types/
    │   ├── auto-imports.d.ts         # 自动导入类型
    │   └── components.d.ts           # 组件类型
    └── utils/
        ├── request.ts                # HTTP请求封装
        └── permission.ts             # 权限工具
```


### 3.7 uni-app 移动端（src/uni_app/）

```
src/uni_app/
├── api_gateway.py                    # 服务端适配层
└── project/                          # uni-app项目
    ├── App.vue                       # 根组件
    ├── main.js                       # 应用入口
    ├── manifest.json                 # 应用配置
    ├── pages.json                    # 路由配置
    ├── uni.scss                      # 全局样式
    ├── package.json                  # 项目依赖
    ├── components/
    │   └── EmptyState.vue            # 空状态组件
    ├── api/
    │   ├── config.js                 # API环境配置
    │   └── index.js                  # API统一封装
    ├── store/
    │   ├── index.js
    │   └── modules/
    │       ├── user.js               # 用户模块
    │       └── portfolio.js          # 组合模块
    ├── utils/
    │   ├── request.js                # HTTP请求封装
    │   ├── auth.js                   # 认证工具
    │   └── format.js                 # 格式化工具
    ├── static/
    │   ├── images/
    │   │   ├── logo.png              # 应用Logo
    │   │   └── splash.png            # 启动页背景
    │   └── uniicons.ttf              # 图标字体
    └── pages/
        ├── index/                    # 仪表盘
        ├── positions/                # 持仓管理
        ├── strategy/                 # 策略管理
        ├── trades/                   # 交易记录
        └── login/                    # 登录
```


## 第四章：文件统计

| 目录 | 文件数 | 说明 |
|------|:------:|------|
| src/api/ | 26 | ★ API路由（+6个新增） |
| src/config/ | 5 | 配置层 |
| src/core/data/ | 24 | 数据源适配器 + 内置数据模块 |
| src/core/backtest/ | 10 | ★ 回测引擎（+组合回测） |
| src/core/strategy/ | 14 | ★ 策略引擎（+策略组合+热加载） |
| src/core/execution/ | 13 | 交易执行器 |
| src/core/analysis/ | 10 | ★ 分析模块（+风险指标+Brinson+扫描器） |
| src/core/optimizer/ | 2 | ★ 优化模块（+组合优化） |
| src/core/ai/ | 5 | ★ AI模块（+Kronos适配器） |
| src/core/models/ | 4 | 数据模型 |
| src/core/storage/ | 4 | 存储层 + ORM |
| src/core/notification/ | 7 | ★ 通知模块（新增） |
| src/core/factors/ | 4 | ★ 因子模块（新增） |
| src/core/sandbox/ | 2 | ★ 沙箱模块（新增） |
| src/core/security/ | 1 | 安全模块 |
| src/core/account/ | 1 | 账户管理 |
| src/core/utils/ | 7 | 工具函数（+限流器） |
| **src/strategies/** | **21** | ★ 20个策略 + 自定义目录 |
| **src/model/** | **3** | ★ Kronos AI模型（新增） |
| src/web/src/api/ | 16 | ★ 前端API（+3个） |
| src/web/src/views/ | 20 | ★ 前端页面（+5个） |
| src/web/src/store/ | 10 | ★ Pinia状态（+6个） |
| src/web/src/components/ | 9 | ★ 公共组件（+5个） |
| src/web/src/composables/ | 3 | ★ 可组合函数（新增） |
| src/web/src/directives/ | 1 | ★ 自定义指令（新增） |
| src/uni_app/ | 20+ | uni-app移动端 |
| test/ | 4 | 测试文件 |
| sh/ | 10 | 脚本文件 |
| docs/ | 29 | 文档文件 |
| db/ | 2 | 数据库脚本 |
| 根目录 | 9 | 配置文件 |

**总计：约 300+ 个文件**

**版本对比（V4.0 → V6.0）**：
- API层：23 → 26 个文件（+3个：通知/导出/因子/审计/健康）
- 前端API：13 → 16 个文件（+3个）
- 前端视图：17 → 20 个页面（+3个）
- 前端Store：2 → 10 个模块（+8个）
- 公共组件：0 → 9 个组件（+9个）
- 新增模块：notification/（7文件），factors/（4文件），sandbox/（2文件），model/（3文件）


## 第五章：关键路径说明

| 项目 | 路径 |
|------|------|
| **应用入口** | `src/main.py` |
| **API路由** | `src/api/v1_api.py` |
| **认证API** | `src/api/auth_api.py` |
| **配置加载** | `src/config/settings.py` |
| **数据库ORM** | `src/core/storage/orm/models.py` |
| **策略基类** | `src/core/strategy/base_strategy.py` |
| **策略实现** | `src/strategies/` |
| **自定义策略** | `src/strategies/custom/` |
| **内置数据源** | `src/core/data/builtin_adapter.py` |
| **Kronos模型** | `src/model/kronos.py` |
| **因子注册中心** | `src/core/factors/factor_registry.py` |
| **通知网关** | `src/core/notification/notification_gateway.py` |
| **统一脚本** | `sh/manage.sh` |
| **Web前端入口** | `src/web/index.html` |
| **Web主应用** | `src/web/src/main.ts` |
| **Web路由配置** | `src/web/src/router/index.ts` |
| **数据根目录** | `data/`（可配置 `DATA_ROOT`） |
| **日志目录** | `~/dev/app/logs/` |
| **PID文件** | `~/dev/app/run/agiquant.pid` |


## 第六章：版本记录

| 版本 | 日期 | 说明 |
|------|------|------|
| V1.0 | 2026-06-15 | 初始版本 |
| V2.0 | 2026-06-19 | 目录结构规范化，新增内置数据源、事件驱动回测、插件式策略 |
| V3.0 | 2026-06-23 | 策略目录从 `src/core/strategy/plugins/` 迁移到 `src/strategies/` |
| V4.0 | 2026-06-23 | Web控制台升级为Vue3+TypeScript架构，新增认证系统、WebSocket |
| V5.0 | 2026-06-23 | ★ 新增通知模块、因子模块、沙箱模块、Kronos AI模型 |
| **V6.0** | **2026-06-23** | ★ **全功能版**：新增组合回测、多策略组合、品种扫描、RBAC权限、17种K线周期 |

---
