# AgiQuant — 系统架构与工程说明书

**版本：V1.1**
**制定日期：2026年6月26日**
**最后更新：2026年6月26日**
**项目名称：AgiQuant（吉宽）**


## 第一章：项目概述

### 1.1 项目简介

AgiQuant 是基于江恩（W.D. Gann）交易理论的AI量化交易系统，融合了 **AI（人工智能）** 与 **AGI（通用人工智能）** 的前沿理念。本说明书详细描述了 V5.3.0 版本的完整工程目录结构与文件功能。

**工程根目录**：`agiquant/`

**技术架构**：
- **后端**：FastAPI + SQLAlchemy + Django Admin
- **管理后台**：Django Admin + django-simpleui（挂载在 FastAPI 同一进程）
- **前端**：Django Admin 自动生成 + 自定义模板视图（20+功能页面）
- **App/小程序**：FastAPI REST API + JWT 认证

### 1.2 项目命名原则

| 原则 | 说明 |
|------|------|
| **音译匹配** | 中文名与英文名发音高度接近，便于跨语言传播 |
| **意译呼应** | 中文名应体现项目的核心价值与愿景 |
| **简洁有力** | 名称应简短、易记、易传播 |
| **独特性** | 在互联网上具有较高的辨识度 |
| **寓意积极** | 在金融投资领域具有积极的联想与品牌亲和力 |

### 1.3 品牌故事

> **"从形态中看见时机，在周期里把握趋势。"**

AgiQuant 致力于将 **百年江恩理论** 与 **现代人工智能技术** 深度融合，打造一套兼具 **传统智慧** 与 **前沿科技** 的量化交易系统。


## 第二章：项目名称与品牌

### 2.1 英文名「AgiQuant」详解

| 部分 | 含义 | 说明 |
|------|------|------|
| **Agi** | **A**I + **G**ann + **i**ntelligence | 人工智能、江恩理论与智能化的融合 |
| **Quant** | **Quant**itative Trading | 量化交易领域 |

**深层含义**：

| 层级 | 解读 |
|------|------|
| **表层（显式）** | AI + Gann + Quant = 人工智能驱动的江恩量化交易系统 |
| **深层（隐式）** | AGI + Quant = 通用人工智能驱动的量化交易系统 |

### 2.2 中文名「吉宽」详解

| 字 | 发音对应 | 含义 |
|----|----------|------|
| **吉** | AgiQuant 中的 **"gi"** | 吉祥、好运、顺利 |
| **宽** | AgiQuant 中的 **"Quant"** | 宽广、宽裕、包容 |

### 2.3 品牌口号

| 场景 | 口号 |
|------|------|
| **品牌口号** | "吉宽 — 让量化交易更宽广" |
| **短介绍** | "吉宽：AI 驱动的江恩量化交易系统" |
| **Slogan** | "吉时入手，宽行天下" |


## 第三章：根目录结构

```
agiquant/
│
├── src/                              # 源码根目录
├── sh/                               # 脚本目录（5个文件）
├── docs/                             # 文档目录
├── db/                               # 数据库脚本目录
├── data/                             # 运行时数据目录
├── img/                              # 图片资源目录
├── requirements.txt                  # Python 依赖清单
├── setup.py                          # 安装打包脚本
├── log/                              # 日志目录（运行时生成）
├── .env                              # 环境变量配置文件
├── .env.example                      # 环境变量配置模板
├── .gitignore                        # Git 忽略规则
├── README.md                         # 项目说明（中文）
├── README.en.md                      # 项目说明（英文）
└── LICENSE                           # AGPL-3.0 许可证
```


## 第四章：源码目录（src/）详细结构

```
src/
│
├── admin/                             # ★ Django 管理后台
│   ├── __init__.py                    # 包初始化（指定默认应用配置）
│   ├── manage.py                      # Django 管理工具入口
│   ├── apps.py                        # Django 应用配置（AdminConfig）
│   ├── admin.py                       # Admin 注册（12个模型，含品牌配置）
│   ├── models.py                      # Django ORM 模型（16张表，与FastAPI共用）
│   ├── views.py                       # 自定义视图（39个视图/API函数）
│   │
│   ├── config/                        # Django 配置目录
│   │   ├── __init__.py
│   │   ├── settings.py                # Django 主配置（含SimpleUI品牌/LOGO）
│   │   ├── urls.py                    # Django URL 路由（59条路由）
│   │   └── wsgi.py                    # Django WSGI 入口
│   │
│   ├── templates/                     # Django HTML 模板（17个文件）
│   │   ├── base_site.html             # 基础模板（覆盖Admin默认）
│   │   ├── dashboard.html             # 仪表盘
│   │   ├── market.html                # 行情中心
│   │   ├── kline.html                 # K线图（含ECharts）
│   │   ├── strategy.html              # 策略管理
│   │   ├── studio.html                # 策略工坊（代码编辑器）
│   │   ├── export.html                # 策略导出
│   │   ├── backtest.html              # 回测分析
│   │   ├── optimizer.html             # 参数优化
│   │   ├── attribution.html           # 归因分析
│   │   ├── portfolio.html             # 投资组合
│   │   ├── risk.html                  # 风险控制
│   │   ├── circuit_breaker.html       # 熔断管理
│   │   ├── report.html                # 报告中心
│   │   ├── config.html                # 配置中心
│   │   ├── datasource.html            # 数据源管理
│   │   └── factors.html               # 因子库管理
│   │
│   └── static/                        # 静态文件目录
│       ├── css/                       # CSS 样式
│       │   └── custom.css             # 自定义样式（统计卡片/图表/表格）
│       ├── js/                        # JavaScript 脚本
│       │   ├── dashboard.js           # 仪表盘交互（ECharts图表）
│       │   └── kline.js               # K线图交互（ECharts）
│       ├── img/                       # 图片资源
│       │   ├── logo.png               # 侧边栏 LOGO
│       │   └── login_logo.png         # 登录页 LOGO
│       └── admin/                     # Django Admin 原生静态文件
│
├── api/                              # API 接口层（28个文件）
│   ├── __init__.py
│   ├── v1_api.py                     # API v1 路由聚合
│   ├── auth_api.py                   # JWT 认证 API（App/小程序）
│   ├── portfolio_api.py              # 投资组合 API
│   ├── strategy_api.py               # 策略管理 API
│   ├── strategy_instance_api.py      # 策略实例管理 API
│   ├── custom_strategy_api.py        # 自定义策略 API
│   ├── config_api.py                 # 配置管理 API
│   ├── config_status_api.py          # 配置状态 API
│   ├── optimizer_api.py              # 参数优化 API
│   ├── attribution_api.py            # 归因分析 API
│   ├── report_api.py                 # 报告生成 API
│   ├── backtest_api.py               # 回测 API
│   ├── backtest_engine_api.py        # 回测引擎 API
│   ├── symbol_api.py                 # 品种管理 API
│   ├── fee_api.py                    # 费用计算 API
│   ├── account_api.py                # 账户管理 API
│   ├── market_api.py                 # 行情 API（17种K线周期）
│   ├── ws_market_api.py              # WebSocket 行情 API
│   ├── order_api.py                  # 订单管理 API
│   ├── position_api.py               # 持仓管理 API
│   ├── risk_api.py                   # 风险管理 API
│   ├── third_party_config_api.py     # 第三方配置 API
│   ├── notification_api.py           # 消息通知 API
│   ├── export_api.py                 # 策略导出 API
│   ├── factor_api.py                 # 因子库管理 API
│   ├── audit_api.py                  # 审计日志 API
│   ├── health_api.py                 # 系统健康检查 API
│   └── __init__.py
│
├── config/                           # 配置层
│   ├── __init__.py
│   ├── settings.py                   # 应用配置
│   ├── trading_hours.py              # 交易时段管理
│   ├── futures_config_manager.py     # 期货配置管理器
│   ├── fee_calculator.py             # 费用计算器
│   └── config_center.py              # 配置中心（数据源路由）
│
├── core/                             # 核心业务逻辑
│   ├── __init__.py
│   │
│   ├── data/                         # 数据源层
│   │   ├── __init__.py
│   │   ├── base_data_source.py       # 数据源抽象基类
│   │   ├── data_source_factory.py    # 数据源工厂（懒加载）
│   │   ├── data_source_health.py     # 数据源健康检查
│   │   ├── simulated_adapter.py      # 模拟数据源适配器
│   │   ├── simulated_data/           # 模拟数据模块
│   │   │   ├── __init__.py
│   │   │   ├── data_loader.py        # 本地K线加载器
│   │   │   ├── data_simulator.py     # K线仿真引擎
│   │   │   ├── data_generator.py     # 模拟数据生成器
│   │   │   ├── data_writer.py        # CSV数据写入器
│   │   │   └── realtime_simulator.py # 实时行情仿真器
│   │   ├── tqsdk_adapter.py          # TqSdk 适配器
│   │   ├── xtquant_adapter.py        # miniQMT 适配器
│   │   ├── ctp_adapter.py            # CTP 适配器
│   │   ├── akshare_adapter.py        # AKShare 适配器
│   │   ├── tushare_adapter.py        # Tushare 适配器
│   │   ├── myquant_adapter.py        # 掘金量化适配器
│   │   ├── joinquant_adapter.py      # JoinQuant 适配器
│   │   ├── ricequant_adapter.py      # RiceQuant 适配器
│   │   ├── tickflow_adapter.py       # TickFlow 适配器
│   │   ├── tiger_adapter.py          # 老虎证券适配器
│   │   ├── futu_adapter.py           # 富途证券适配器
│   │   ├── ib_adapter.py             # 盈透证券适配器
│   │   └── oes_adapter.py            # 宽睿OES适配器
│   │
│   ├── backtest/                     # 回测层
│   │   ├── __init__.py
│   │   ├── vectorbt_runner.py        # VectorBT 回测执行器
│   │   ├── event_driven_engine.py    # 事件驱动回测引擎
│   │   ├── portfolio_backtest.py     # 组合回测引擎
│   │   ├── slippage_model.py         # 动态滑点模型
│   │   ├── backtest_compare.py       # 回测对比功能
│   │   ├── data_loader.py            # 回测数据加载器
│   │   ├── bar_generator.py          # K线生成器（17种周期）
│   │   ├── event_bus.py              # 事件总线
│   │   ├── order_executor.py         # 订单执行器
│   │   └── position_manager.py       # 持仓管理器
│   │
│   ├── strategy/                     # 策略引擎
│   │   ├── __init__.py
│   │   ├── signals.py                # 信号检测器
│   │   ├── signal_confirmer.py       # 信号确认器
│   │   ├── risk_manager.py           # 风险管理器
│   │   ├── daily_risk_manager.py     # 日内风控管理器
│   │   ├── trade_engine.py           # 交易引擎
│   │   ├── auto_trader.py            # 自动开仓引擎
│   │   ├── strategy_manager.py       # 策略管理器
│   │   ├── strategy_params.py        # 策略参数管理器
│   │   ├── base_strategy.py          # 策略基类
│   │   ├── plugin_loader.py          # 策略插件加载器
│   │   ├── plugin_manager.py         # 策略插件管理器
│   │   ├── strategy_ensemble.py      # 多策略组合运行器
│   │   └── hot_loader.py             # 热部署加载器
│   │
│   ├── execution/                    # 交易执行层
│   │   ├── __init__.py
│   │   ├── base_executor.py          # 执行器抽象基类
│   │   ├── executor_factory.py       # 执行器工厂
│   │   ├── order_monitor.py          # 订单监控器
│   │   ├── batch_order_executor.py   # 批量订单执行器
│   │   ├── tqsdk_executor.py         # TqSdk 执行器
│   │   ├── ctp_executor.py           # CTP 执行器
│   │   ├── xtquant_executor.py       # miniQMT 执行器
│   │   ├── myquant_executor.py       # 掘金量化执行器
│   │   ├── tiger_executor.py         # 老虎证券执行器
│   │   ├── futu_executor.py          # 富途证券执行器
│   │   ├── ib_executor.py            # 盈透证券执行器
│   │   └── oes_executor.py           # 宽睿OES执行器
│   │
│   ├── analysis/                     # 分析层
│   │   ├── __init__.py
│   │   ├── portfolio_manager.py      # 投资组合管理器
│   │   ├── performance_attribution.py # 绩效归因分析
│   │   ├── report_generator.py       # 报告生成器
│   │   ├── risk_metrics.py           # 高级风险指标
│   │   ├── brinson_attribution.py    # Brinson归因模型
│   │   ├── monthly_heatmap.py        # 月度收益热力图
│   │   ├── symbol_scanner.py         # 品种扫描器
│   │   ├── symbol_pool.py            # 品种池管理器
│   │   └── factor_evaluator.py       # 因子评估器
│   │
│   ├── optimizer/                    # 优化层
│   │   ├── __init__.py
│   │   ├── strategy_optimizer.py     # 策略参数优化器
│   │   └── portfolio_optimizer.py    # 组合优化器
│   │
│   ├── ai/                           # AI 层
│   │   ├── __init__.py
│   │   ├── base_ai_model.py          # AI 模型基类
│   │   ├── sklearn_model.py          # scikit-learn 模型
│   │   ├── lstm_model.py             # PyTorch LSTM 模型
│   │   └── kronos_adapter.py         # Kronos金融大模型适配器
│   │
│   ├── factors/                      # 因子层
│   │   ├── __init__.py
│   │   ├── factor_registry.py        # 因子注册中心
│   │   ├── factor_engine.py          # 因子计算引擎
│   │   └── builtin_factors.py        # 内置因子（33个）
│   │
│   ├── notification/                 # 通知层
│   │   ├── __init__.py
│   │   ├── base_notifier.py          # 通知基类
│   │   ├── notification_gateway.py   # 通知网关
│   │   ├── event_listener.py         # 事件监听器
│   │   └── notifiers/
│   │       ├── wecom_notifier.py     # 企业微信
│   │       ├── dingtalk_notifier.py  # 钉钉
│   │       ├── email_notifier.py     # 邮件
│   │       └── sms_notifier.py       # 短信
│   │
│   ├── sandbox/                      # 沙箱层
│   │   ├── __init__.py
│   │   └── docker_sandbox.py         # Docker容器沙箱
│   │
│   ├── models/                       # 数据模型（Pydantic）
│   │   ├── __init__.py
│   │   ├── order.py                  # 订单模型
│   │   ├── position.py               # 持仓模型
│   │   ├── account.py                # 账户模型
│   │   └── signal.py                 # 信号模型
│   │
│   ├── storage/                      # 存储层
│   │   ├── __init__.py
│   │   ├── database.py               # 数据库管理器
│   │   ├── session.py                # ★ 数据库会话管理
│   │   └── orm/                      # ORM 模型
│   │       ├── __init__.py
│   │       ├── models.py             # ORM 表定义（16张表）
│   │       └── repository.py         # 数据仓库层
│   │
│   ├── account/                      # 账户管理
│   │   ├── __init__.py
│   │   └── account_manager.py        # 资金账号管理器
│   │
│   ├── security/                     # 安全模块
│   │   ├── __init__.py
│   │   └── encryption.py             # AES-256-GCM 加密管理器
│   │
│   └── utils/                        # 工具函数
│       ├── __init__.py
│       ├── logger.py                 # 日志管理
│       ├── symbol_manager.py         # 代码规范管理器
│       ├── symbol_registry.py        # 品种注册表
│       ├── helpers.py                # 辅助函数
│       ├── holiday_fetcher.py        # 节假日管理器
│       └── constants.py              # 常量定义（含17种K线周期）
│
├── strategies/                       # 策略实现（20个）
│   ├── __init__.py
│   ├── s01_trend_follow.py           # S01 趋势跟随策略
│   ├── s02_trend_reversal.py         # S02 趋势反转策略
│   ├── s03_double_bottom.py          # S03 双底交易策略
│   ├── s04_breakout.py               # S04 突破策略
│   ├── s05_rdp_top.py                # S05 顶部反转策略
│   ├── s06_rdp_bottom.py             # S06 底部反转策略
│   ├── s07_exhaustion_gap.py         # S07 衰竭缺口策略
│   ├── s08_fifty_percent_retracement.py # S08 50%回调策略
│   ├── s09_volume_confirm.py         # S09 成交量确认策略
│   ├── s10_gann_time_cycle.py        # S10 江恩时间周期策略
│   ├── s11_gann_angles.py            # S11 江恩角度线策略
│   ├── s12_single_bottom.py          # S12 单底买入策略
│   ├── s13_triple_bottom.py          # S13 三底买入策略
│   ├── s14_percentage_retracement.py # S14 百分比买卖策略
│   ├── s15_three_week_rule.py        # S15 三星期规则策略
│   ├── s16_five_seven_point.py       # S16 5/7点规则策略
│   ├── s17_new_high_low.py           # S17 新高/新低追市策略
│   ├── s18_safest_entry.py           # S18 最安全买卖点策略
│   ├── s19_fast_market.py            # S19 快速市场价位策略
│   ├── s20_resonance.py              # S20 波动法则/共振策略
│   └── custom/                       # 用户自定义策略目录
│
├── model/                            # Kronos AI模型
│   ├── __init__.py
│   ├── module.py                     # BSQuantizer/Transformer
│   └── kronos.py                     # KronosTokenizer/Kronos/KronosPredictor
│
└── main.py                           # ★ 统一入口（FastAPI + Django Admin）
```


## 第五章：Django Admin 模块详细结构

```
src/admin/                            # ★ Django 管理后台
│
├── __init__.py                       # 包初始化
│   └── default_app_config = "src.admin.apps.AdminConfig"
│
├── manage.py                         # Django 管理工具入口
│   └── execute_from_command_line()
│
├── apps.py                           # Django 应用配置
│   └── class AdminConfig(AppConfig)
│       ├── default_auto_field = "django.db.models.BigAutoField"
│       ├── name = "src.admin"
│       ├── label = "agiquant"
│       └── verbose_name = "AgiQuant 管理后台"
│
├── admin.py                          # Admin 注册 + 品牌配置
│   ├── admin.site.site_title = "AgiQuant 量化交易系统"
│   ├── admin.site.site_header = "AgiQuant 量化交易管理后台"
│   ├── admin.site.index_title = "AgiQuant 管理后台首页"
│   ├── CustomUserAdmin               # 自定义用户管理
│   ├── StrategyInstanceAdmin         # 策略实例管理
│   ├── OrderAdmin                    # 订单管理
│   ├── TradeAdmin                    # 交易记录管理
│   ├── DailyEquityAdmin              # 每日权益管理
│   ├── PositionAdmin                 # 持仓快照管理
│   ├── FundingAccountAdmin           # 资金账户管理
│   ├── BacktestTaskAdmin             # 回测任务管理
│   ├── RiskRuleAdmin                 # 风控规则管理
│   ├── ThirdPartyConfigAdmin         # 第三方配置管理
│   ├── NotificationAdmin             # 通知消息管理
│   ├── NotificationConfigAdmin       # 通知配置管理
│   └── AuditLogAdmin                 # 审计日志（只读）
│
├── models.py                         # ORM 模型（16张表）
│   ├── StrategyInstance              # 策略实例表
│   ├── Order                         # 订单表
│   ├── Trade                         # 交易记录表
│   ├── DailyEquity                   # 每日权益表
│   ├── Position                      # 持仓快照表
│   ├── FundingAccount                # 资金账户表
│   ├── BacktestTask                  # 回测任务表
│   ├── RiskRule                      # 风控规则表
│   ├── ThirdPartyConfig              # 第三方配置表
│   ├── Notification                  # 通知消息表
│   ├── NotificationConfig            # 通知配置表
│   └── AuditLog                      # 审计日志表
│
├── views.py                          # 自定义视图（39个视图/API函数）
│   ├── _make_user()                  # 构造用户 dict
│   ├── _run_async()                  # 同步化异步调用
│   ├── _json_response()              # 包装 JsonResponse
│   ├── _safe_call()                  # 安全调用 API 函数
│   ├── dashboard_view()              # 仪表盘页面
│   ├── dashboard_stats_api()         # 统计数据 API
│   ├── dashboard_returns_api()       # 收益曲线 API
│   ├── dashboard_allocation_api()    # 资产配置 API
│   ├── market_view()                 # 行情中心页面
│   ├── kline_view()                  # K线图页面
│   ├── market_data_api()             # 行情数据 API
│   ├── kline_data_api()              # K线数据 API
│   ├── strategy_view()               # 策略管理页面
│   ├── studio_view()                 # 策略工坊页面
│   ├── export_view()                 # 策略导出页面
│   ├── strategy_list_api()           # 策略列表 API
│   ├── strategy_action_api()         # 策略启停 API
│   ├── studio_save_api()             # 保存策略 API
│   ├── studio_verify_api()           # 验证策略 API
│   ├── studio_deploy_api()           # 部署策略 API
│   ├── export_strategy_api()         # 导出策略 API
│   ├── backtest_view()               # 回测分析页面
│   ├── optimizer_view()              # 参数优化页面
│   ├── backtest_run_api()            # 执行回测 API
│   ├── backtest_tasks_api()          # 回测任务 API
│   ├── optimizer_run_api()           # 执行优化 API
│   ├── optimizer_history_api()       # 优化历史 API
│   ├── portfolio_view()              # 投资组合页面
│   ├── attribution_view()            # 归因分析页面
│   ├── portfolio_summary_api()       # 组合概览 API
│   ├── portfolio_equity_api()        # 权益曲线 API
│   ├── attribution_data_api()        # 归因数据 API
│   ├── risk_view()                   # 风险控制页面
│   ├── circuit_breaker_view()        # 熔断管理页面
│   ├── risk_rules_list_api()         # 风控规则列表 API
│   ├── risk_rule_enable_api()        # 启用规则 API
│   ├── risk_rule_disable_api()       # 禁用规则 API
│   ├── risk_rule_create_api()        # 创建规则 API
│   ├── risk_rule_update_api()        # 更新规则 API
│   ├── risk_rule_delete_api()        # 删除规则 API
│   ├── risk_monitor_api()            # 风控监控 API
│   ├── circuit_breaker_rules_api()   # 熔断规则列表 API
│   ├── circuit_breaker_create_api()  # 创建熔断 API
│   ├── circuit_breaker_reset_api()   # 重置熔断 API
│   ├── report_view()                 # 报告中心页面
│   ├── report_generate_api()         # 生成报告 API
│   ├── report_list_api()             # 报告列表 API
│   ├── report_schedules_api()        # 定时报告列表 API
│   ├── report_schedule_create_api()  # 创建定时报告 API
│   ├── report_schedule_delete_api()  # 删除定时报告 API
│   ├── config_view()                 # 配置中心页面
│   ├── datasource_view()             # 数据源管理页面
│   ├── factors_view()                # 因子库管理页面
│   ├── datasource_list_api()         # 数据源列表 API
│   ├── datasource_check_api()        # 健康检查 API
│   ├── factors_list_api()            # 因子列表 API
│   ├── factors_evaluate_api()        # 因子评估 API
│   ├── factors_register_api()        # 因子注册 API
│   ├── third_party_config_list_api() # 第三方配置列表 API
│   ├── third_party_config_save_api() # 保存第三方配置 API
│   └── third_party_config_delete_api()# 删除第三方配置 API
│
├── config/                           # Django 配置目录
│   ├── __init__.py
│   ├── settings.py                   # Django 主配置
│   │   ├── INSTALLED_APPS            # simpleui, django.contrib.admin, src.admin
│   │   ├── MIDDLEWARE                # Django 中间件
│   │   ├── DATABASES                 # SQLite（与FastAPI共用）
│   │   ├── TEMPLATES                 # 模板配置（templates/目录）
│   │   ├── STATIC_URL / STATIC_ROOT  # 静态文件配置
│   │   ├── FASTAPI_BASE_URL          # FastAPI 服务地址
│   │   ├── SIMPLEUI_LOGO             # 侧边栏 LOGO
│   │   ├── SIMPLEUI_LOGIN_LOGO       # 登录页 LOGO
│   │   ├── SIMPLEUI_INDEX            # 品牌名称
│   │   ├── SIMPLEUI_HOME_TITLE       # 站点标题
│   │   ├── SIMPLEUI_HOME_TEXT        # 首页标题
│   │   ├── SIMPLEUI_ICON             # 菜单图标映射
│   │   └── SIMPLEUI_CONFIG           # 完整菜单配置（11个菜单组）
│   ├── urls.py                       # URL 路由配置（59条路由）
│   │   ├── 仪表盘路由（4个）
│   │   ├── 行情中心路由（2个）
│   │   ├── K线图路由（3个）
│   │   ├── 策略管理路由（3个）
│   │   ├── 策略工坊路由（4个）
│   │   ├── 策略导出路由（2个）
│   │   ├── 回测分析路由（3个）
│   │   ├── 参数优化路由（3个）
│   │   ├── 归因分析路由（2个）
│   │   ├── 投资组合路由（3个）
│   │   ├── 风险控制路由（8个）
│   │   ├── 熔断管理路由（4个）
│   │   ├── 报告中心路由（6个）
│   │   ├── 配置中心路由（4个）
│   │   ├── 数据源管理路由（3个）
│   │   ├── 因子库管理路由（4个）
│   │   └── admin.site.urls           # Django Admin 原生
│   └── wsgi.py                       # WSGI 入口
│
├── templates/                        # HTML 模板（17个文件）
│   ├── base_site.html                # 基础模板
│   ├── dashboard.html                # 仪表盘
│   ├── market.html                   # 行情中心
│   ├── kline.html                    # K线图（ECharts）
│   ├── strategy.html                 # 策略管理
│   ├── studio.html                   # 策略工坊
│   ├── export.html                   # 策略导出
│   ├── backtest.html                 # 回测分析
│   ├── optimizer.html                # 参数优化
│   ├── attribution.html              # 归因分析
│   ├── portfolio.html                # 投资组合
│   ├── risk.html                     # 风险控制
│   ├── circuit_breaker.html          # 熔断管理
│   ├── report.html                   # 报告中心
│   ├── config.html                   # 配置中心
│   ├── datasource.html               # 数据源管理
│   └── factors.html                  # 因子库管理
│
└── static/                           # 静态文件
    ├── css/
    │   └── custom.css                # 自定义样式
    ├── js/
    │   ├── dashboard.js              # 仪表盘脚本
    │   └── kline.js                  # K线图脚本
    ├── img/
    │   ├── logo.png                  # 侧边栏 LOGO
    │   └── login_logo.png            # 登录页 LOGO
    └── admin/                        # Django Admin 原生静态文件
```


## 第六章：脚本目录（sh/）详细结构

```
sh/
├── agiquant.sh                       # ★ 统一服务管理脚本（FastAPI + Django Admin）
├── django.sh                         # Django Admin 管理脚本
├── fixbugs.sh                        # 修复脚本
├── init_db.py                        # 数据库初始化（FastAPI 表）
└── add_license_header.py             # 许可证头添加脚本
```


## 第七章：文档目录（docs/）详细结构

```
docs/
├── 01-核心文档/
│   ├── AgiQuant 本地K线数据使用规范.md
│   ├── AgiQuant 后端功能与接口说明书.md
│   ├── AgiQuant 前端功能说明书.md
│   ├── AgiQuant 交易规则白皮书.md
│   ├── AgiQuant 数据源与交易接口功能清单及配置使用说明.md
│   ├── AgiQuant 完整测试体系文档.md
│   └── AgiQuant 系统架构与工程说明书.md
│
├── 02-开发测试/
│   ├── 表结构说明.md
│   ├── 测试指南.md
│   ├── 策略编写说明.md
│   ├── 错误码对照表.md
│   ├── 代码规范.md
│   ├── 技术选型说明.md
│   ├── 开发环境搭建指南.md
│   ├── 量化策略开发规范.md
│   ├── 数据库设计说明书.md
│   ├── 数据库ER图.md
│   ├── 数据迁移指南.md
│   ├── 数据字典.md
│   ├── 系统架构说明书.md
│   ├── 项目名称说明.md
│   ├── 新增策略插件指南.md
│   ├── 新增交易接口指南.md
│   ├── 新增数据源指南.md
│   ├── 映射文件字段说明.md
│   ├── API设计规范.md
│   ├── API文档.md
│   ├── Git工作流.md
│   └── WebSocket接口文档.md
│
├── 03-部署运维/
│   ├── 安装与使用说明书.md
│   ├── 部署指南.md
│   ├── 故障排查手册.md
│   ├── 配置参数说明文档.md
│   └── 运维手册.md
│
└── 04-交接辅助/
    ├── 常见问题FAQ.md
    ├── 交接清单.md
    ├── 联系人清单.md
    ├── 下一步工作计划.md
    ├── 项目交接总览.md
    ├── 项目联系人.md
    ├── 已知问题清单.md
    └── README.md
```


## 第八章：数据库脚本目录（db/）详细结构

```
db/
├── schema.sql                        # 手动建表脚本（备用）
└── alembic.ini                       # Alembic 配置文件
```


## 第九章：数据目录（data/）详细结构

```
data/
├── README.md                         # 目录说明文档
├── holidays.json                     # 节假日数据
├── trading.db                        # SQLite 数据库（运行时生成）
├── base/                             # 映射文件目录
│   ├── stock_codes.csv               # 股票映射
│   ├── fund_codes.csv                # 基金映射
│   ├── future_config.csv             # 期货默认配置
│   ├── futures_config_temp.csv       # 期货动态配置（运行时生成）
│   └── zscodes.csv                   # 指数映射
├── code/                             # K线数据目录
│   └── d/                            # 日线数据
└── last/                             # 最后交易日数据
```


## 第十章：Django Admin 功能页面清单

| # | 页面 | 路径 | 模板文件 | 视图函数 |
|:-:|------|------|----------|----------|
| 1 | 仪表盘 | `/admin/dashboard/` | `dashboard.html` | `dashboard_view` |
| 2 | 行情中心 | `/admin/market/` | `market.html` | `market_view` |
| 3 | K线图 | `/admin/kline/` | `kline.html` | `kline_view` |
| 4 | 策略管理 | `/admin/strategy/` | `strategy.html` | `strategy_view` |
| 5 | 策略工坊 | `/admin/studio/` | `studio.html` | `studio_view` |
| 6 | 策略导出 | `/admin/export/` | `export.html` | `export_view` |
| 7 | 回测分析 | `/admin/backtest/` | `backtest.html` | `backtest_view` |
| 8 | 参数优化 | `/admin/optimizer/` | `optimizer.html` | `optimizer_view` |
| 9 | 归因分析 | `/admin/attribution/` | `attribution.html` | `attribution_view` |
| 10 | 投资组合 | `/admin/portfolio/` | `portfolio.html` | `portfolio_view` |
| 11 | 风险控制 | `/admin/risk/` | `risk.html` | `risk_view` |
| 12 | 熔断管理 | `/admin/circuit-breaker/` | `circuit_breaker.html` | `circuit_breaker_view` |
| 13 | 报告中心 | `/admin/report/` | `report.html` | `report_view` |
| 14 | 配置中心 | `/admin/config/` | `config.html` | `config_view` |
| 15 | 数据源管理 | `/admin/datasource/` | `datasource.html` | `datasource_view` |
| 16 | 因子库管理 | `/admin/factors/` | `factors.html` | `factors_view` |


## 第十一章：文件统计

| 目录 | 文件数 | 说明 |
|------|:------:|------|
| src/admin/ | 30+ | ★ Django 管理后台（含模板/静态文件） |
| src/api/ | 28 | API 路由 |
| src/config/ | 5 | 配置层 |
| src/core/ | 100+ | 核心业务逻辑 |
| src/strategies/ | 21 | 20个策略 + custom目录 |
| src/model/ | 3 | Kronos AI模型 |
| sh/ | 5 | 脚本文件 |
| docs/ | 40+ | 文档文件 |
| db/ | 2 | 数据库脚本 |
| 根目录 | 9 | 配置文件 |
| **总计** | **300+** | |


## 第十二章：版本变更说明（V7.0 → V7.1）

| 变更项 | V7.0 | V7.1 | 说明 |
|--------|:----:|:----:|------|
| Admin 目录结构 | `apps/core/` | 扁平化结构 | 移除 `apps/core/`，文件直接放在 `admin/` 下 |
| Admin 模型文件 | `apps/core/models.py` | `models.py` | 移至 admin 根目录 |
| Admin 注册文件 | `apps/core/admin.py` | `admin.py` | 移至 admin 根目录 |
| 视图文件 | 无 | `views.py` | 新增自定义视图 |
| 模板目录 | `templates/admin/` | `templates/` | 模板直接放在 templates 目录下 |
| 静态文件 | 无 | `static/` | 新增 CSS/JS/IMG 目录 |
| 模板数量 | 1 个 | 17 个 | 新增所有功能页面模板 |
| 静态文件 | 无 | 4 个 | CSS + JS + 图片 |


## 第十三章：关键路径说明

| 项目 | 路径 |
|------|------|
| **统一入口** | `src/main.py` |
| **Django Admin 根目录** | `src/admin/` |
| **Django 配置** | `src/admin/config/settings.py` |
| **Django URL 路由** | `src/admin/config/urls.py` |
| **Django ORM 模型** | `src/admin/models.py` |
| **Admin 注册** | `src/admin/admin.py` |
| **自定义视图** | `src/admin/views.py` |
| **HTML 模板** | `src/admin/templates/` |
| **静态文件** | `src/admin/static/` |
| **API 路由** | `src/api/v1_api.py` |
| **认证 API** | `src/api/auth_api.py` |
| **数据库会话** | `src/core/storage/session.py` |
| **配置加载** | `src/config/settings.py` |
| **模拟数据源** | `src/core/data/simulated_adapter.py` |
| **策略基类** | `src/core/strategy/base_strategy.py` |
| **策略实现** | `src/strategies/` |
| **统一脚本** | `sh/agiquant.sh` |
| **Django 管理脚本** | `sh/django.sh` |
| **数据库初始化** | `sh/init_db.py` |
| **数据根目录** | `data/` |


## 第十四章：配置项说明

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DATABASE_URL` | `sqlite:///data/trading.db` | 数据库连接 |
| `AITRADING_MASTER_KEY` | - | AES-256-GCM 主密钥 |
| `DJANGO_SECRET_KEY` | - | Django 密钥 |
| `JWT_SECRET` | - | JWT 密钥（App认证） |
| `HISTORY_DATA_SIMULATION_ENABLED` | `true` | 历史数据仿真开关 |
| `DATA_ROOT` | `data/` | 数据存储根目录 |
| `STRATEGY_PLUGIN_DIR` | `src/strategies` | 策略插件目录 |
| `SIMPLEUI_LOGO` | `/static/img/logo.png` | 侧边栏 LOGO |
| `SIMPLEUI_LOGIN_LOGO` | `/static/img/login_logo.png` | 登录页 LOGO |
| `SIMPLEUI_INDEX` | `AgiQuant` | 品牌名称 |
| `FASTAPI_BASE_URL` | `http://localhost:8000/api/v1` | FastAPI 服务地址 |


## 第十五章：版本记录

| 版本 | 日期 | 说明 |
|------|------|------|
| V1.0 | 2026-06-15 | 初始版本 |
| V2.0 | 2026-06-19 | 目录结构规范化 |
| V3.0 | 2026-06-23 | 策略目录迁移 |
| V4.0 | 2026-06-23 | Vue3+TypeScript 前端 |
| V5.0 | 2026-06-23 | 新增通知/因子/沙箱/Kronos |
| V6.0 | 2026-06-23 | 全功能版 |
| V6.1 | 2026-06-24 | 模拟数据源更名为 simulated |
| V7.0 | 2026-06-25 | ★ Django Admin 替代 Vue 前端 |
| V7.1 | 2026-06-26 | ★ 更新 Admin 目录结构（扁平化） |
| **V1.0** | **2026-06-26** | ★ **系统架构与工程说明书（初始合并版本）** |
| **V1.1** | **2026-06-26** | ★ **修正：views.py 28→39个函数，URL 20+→59条，sh/ 3→5个文件，docs/核心文档文件名同步** |


**文档结束**
