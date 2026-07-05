# AgiQuant — 系统架构与工程说明书

**版本：V5.0**
**制定日期：2026年6月26日**
**最后更新：2026年7月5日**
**项目名称：AgiQuant（吉宽）**
**系统版本：V5.3.0**


## 第一章：项目概述

### 1.1 项目简介

AgiQuant 是基于江恩（W.D. Gann）交易理论的AI量化交易系统，融合了 **AI（人工智能）** 与 **AGI（通用人工智能）** 的前沿理念。本说明书详细描述了 V5.3.0 版本的完整工程目录结构与文件功能。

**工程根目录**：`agiquant/`

**技术架构**：
- **后端**：FastAPI + SQLAlchemy + JWT 认证 + RBAC权限
- **管理后台**：Vue3 + Element Plus + ECharts SPA（单页应用，58个功能页面）
- **前端**：Vue3 + Composition API + Pinia 状态管理
- **认证**：JWT Token + SVG验证码
- **数据源**：14个适配器（期货默认 TqSdk，股票默认 TickFlow，支持智能路由与自动回退）
- **交易接口**：8个执行器（CTP、TqSdk、XtQuant、MyQuant、Futu、Tiger、IB、OES）
- **权限**：4级RBAC（superadmin/admin/trader/viewer）
- **AI 能力**：内嵌 Kronos 金融大模型（102M参数）+ sklearn/LSTM + DeepSeek 等外部模型集成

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
├── src/                              # 源码根目录（300+文件）
├── sh/                               # 脚本目录（6个文件）
├── docs/                             # 文档目录（40+文件）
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
├── web/                                # ★ Vue3 前端管理后台
│   ├── package.json                    # 前端依赖配置
│   ├── vite.config.js                  # Vite 构建配置
│   ├── index.html                      # SPA 入口 HTML
│   ├── dist/                           # 构建产物（FastAPI 静态文件服务）
│   └── src/
│       ├── main.js                     # Vue3 应用入口
│       ├── App.vue                     # 根组件
│       ├── api/                        # API 封装层
│       │   ├── request.js              # Axios 实例 + JWT 拦截器
│       │   ├── auth.js                 # 认证 API
│       │   └── index.js                # 管理后台 API 汇总（30+接口）
│       ├── router/                     # 路由配置
│       │   └── index.js                # 58 个页面路由 + 登录守卫
│       ├── stores/                     # Pinia 状态管理
│       │   └── auth.js                 # 认证状态（JWT Token 持久化）
│       ├── layouts/                    # 布局组件
│       │   └── AdminLayout.vue         # 管理后台布局（侧边栏+顶栏）
│       ├── views/                      # 页面组件（58个）
│       │   ├── login/                  # 登录页（含验证码）
│       │   ├── dashboard/              # 仪表盘
│       │   ├── market/                 # 行情中心/AI分析/AI预测
│       │   ├── kline/                  # K线图表（ECharts）
│       │   ├── strategy/               # 策略管理/实例/工坊/导出/组合
│       │   ├── backtest/               # 回测分析
│       │   ├── optimizer/              # 参数优化
│       │   ├── portfolio/              # 投资组合/归因分析
│       │   ├── risk/                   # 风控规则/熔断管理
│       │   ├── report/                 # 报告中心/计划/账户/详情
│       │   ├── trade/                  # 交易计划/信号/模板/详情
│       │   ├── config/                 # 配置中心/数据源/交易接口/因子/AI模型
│       │   ├── monitor/                # 监控中心/策略/资金/通知/API/系统
│       │   └── system/                 # 账户/订单/持仓/审计/用户/角色
│       ├── components/                 # 公共组件
│       ├── styles/                     # 全局样式
│       └── utils/                      # 工具函数
│           └── websocket.js           # ★ WebSocket客户端（自动重连/心跳/主题订阅）
│
├── auth/                               # ★ 用户认证模块
│   ├── __init__.py                     # 模块初始化
│   ├── models.py                       # 用户模型（SQLAlchemy ORM）+ RBAC权限
│   ├── service.py                      # 认证服务（密码哈希、用户CRUD、权限检查）
│   └── captcha.py                      # SVG验证码生成器
│
├── api/                              # API 接口层（31个文件）
│   ├── __init__.py
│   ├── v1_api.py                     # API v1 路由聚合
│   ├── auth_api.py                   # JWT 认证 API（登录/验证码/用户管理）
│   ├── admin_api.py                  # ★ 管理后台 API（30+端点，Vue3前端调用）
│   ├── dependencies.py               # FastAPI 依赖注入（认证/权限）
│   ├── symbol_search_api.py          # ★ 智能品种搜索 API（模糊搜索/自动补全）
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
│   ├── ws_market_api.py              # WebSocket 行情推送 API
│   ├── ws_trade_api.py               # ★ WebSocket 交易推送 API（信号/订单/持仓）
│   ├── ws_monitor_api.py             # ★ WebSocket 监控推送 API（风控/策略/通知）
│   ├── order_api.py                  # 订单管理 API
│   ├── position_api.py               # 持仓管理 API
│   ├── risk_api.py                   # 风险管理 API
│   ├── third_party_config_api.py     # 第三方配置 API
│   ├── notification_api.py           # 消息通知 API
│   ├── export_api.py                 # 策略导出 API
│   ├── factor_api.py                 # 因子库管理 API
│   ├── audit_api.py                  # 审计日志 API
│   └── health_api.py                 # 系统健康检查 API
│
├── config/                           # 配置层（8个文件）
│   ├── __init__.py
│   ├── settings.py                   # 应用配置
│   ├── admin_settings.py             # Admin 管理后台配置
│   ├── trading_hours.py              # 交易时段管理
│   ├── futures_config_manager.py     # 期货配置管理器
│   ├── fee_calculator.py             # 费用计算器
│   ├── config_center.py              # 配置中心（数据源路由）
│   └── openctp_dc_sync.py            # OpenCTP 数据同步
│
├── core/                             # 核心业务逻辑
│   ├── __init__.py
│   │
│   ├── data/                         # 数据源层（14个适配器 + 本地数据模块）
│   │   ├── __init__.py
│   │   ├── base_data_source.py       # 数据源抽象基类
│   │   ├── data_source_factory.py    # 数据源工厂（懒加载）
│   │   ├── data_source_health.py     # 数据源健康检查（5种状态机）
│   │   ├── market_data_gateway.py    # ★ 行情网关（智能路由/故障切换）
│   │   ├── quotation.py              # 行情数据模型（Kline/Quotation）
│   │   ├── builtin_adapter.py        # 内置数据源适配器（本地K线）
│   │   ├── tqsdk_adapter.py          # TqSdk 适配器（期货默认）
│   │   ├── xtquant_adapter.py        # miniQMT 适配器
│   │   ├── ctp_adapter.py            # CTP 适配器
│   │   ├── akshare_adapter.py        # AKShare 适配器
│   │   ├── tushare_adapter.py        # Tushare 适配器
│   │   ├── myquant_adapter.py        # 掘金量化适配器
│   │   ├── joinquant_adapter.py      # JoinQuant 适配器
│   │   ├── ricequant_adapter.py      # RiceQuant 适配器
│   │   ├── tickflow_adapter.py       # TickFlow 适配器（股票默认）
│   │   ├── tiger_adapter.py          # 老虎证券适配器
│   │   ├── futu_adapter.py           # 富途证券适配器
│   │   ├── ib_adapter.py             # 盈透证券适配器
│   │   ├── oes_adapter.py            # 宽睿OES适配器
│   │   ├── sina_utils.py             # 新浪财经工具
│   │   ├── sohu_utils.py             # 搜狐财经工具
│   │   ├── tencent_utils.py          # 腾讯财经工具
│   │   └── local_data/               # 本地K线数据模块
│   │       ├── __init__.py
│   │       ├── data_loader.py        # 本地K线加载器
│   │       ├── data_writer.py        # CSV数据写入器
│   │       ├── data_updater.py       # 数据更新器
│   │       ├── data_checker.py       # 数据完整性校验器
│   │       ├── data_date_mgr.py      # 数据日期管理器
│   │       ├── kline_convert.py      # K线周期转换
│   │       ├── kline_download.py     # K线数据下载（requests，无Playwright）
│   │       ├── main_future.py        # 主力合约管理
│   │       └── equity_update.py      # 分红送股更新
│   │
│   ├── backtest/                     # 回测层（12个文件）
│   │   ├── __init__.py
│   │   ├── vectorbt_runner.py        # ★ VectorBT 回测执行器
│   │   ├── event_driven_engine.py    # 事件驱动回测引擎（集成V9.5管道）
│   │   ├── portfolio_backtest.py     # 组合回测引擎
│   │   ├── slippage_model.py         # 动态滑点模型
│   │   ├── backtest_compare.py       # 回测对比功能
│   │   ├── data_loader.py            # 回测数据加载器
│   │   ├── bar_generator.py          # K线生成器（17种周期）
│   │   ├── event_bus.py              # 事件总线
│   │   ├── order_executor.py         # 订单执行器
│   │   ├── position_manager.py       # 持仓管理器
│   │   └── v95_strategy_loader.py    # ★ V9.5策略加载器（支持所有规则）
│   │
│   ├── strategy/                     # 策略引擎（14个文件）
│   │   ├── __init__.py
│   │   ├── signals.py                # 信号检测器（旧版，已废弃）
│   │   ├── signal_confirmer.py       # 信号确认器（含AI辅助确认）
│   │   ├── risk_manager.py           # 风险管理器（V9.5版，集成N值引擎）
│   │   ├── daily_risk_manager.py     # 日内风控管理器
│   │   ├── trade_engine.py           # 交易引擎
│   │   ├── auto_trader.py            # ★ 自动开仓引擎（V9.5版，集成SignalRouter+TradePipeline）
│   │   ├── strategy_manager.py       # 策略管理器
│   │   ├── strategy_params.py        # 策略参数管理器
│   │   ├── base_strategy.py          # 策略基类
│   │   ├── plugin_loader.py          # 策略插件加载器
│   │   ├── plugin_manager.py         # 策略插件管理器
│   │   ├── strategy_ensemble.py      # 多策略组合运行器
│   │   ├── hot_loader.py             # 热部署加载器
│   │   ├── signal_router.py          # ★ 信号路由器（V9.5，4种执行模式）
│   │   ├── trade_pipeline.py         # ★ 统一交易管道（V9.5，风控全链路）
│   │   ├── plan_manager.py           # ★ 计划管理器（ORM+内存版）
│   │   ├── trading_scheduler.py      # ★ 交易调度器（盘前/盘中/盘后）
│   │   └── scheduler_factory.py      # 调度器工厂
│   │
│   ├── risk/                         # ★ V9.5风控引擎（22个模块）
│   │   ├── __init__.py
│   │   ├── risk_constants.py         # V9.5风控常量
│   │   ├── n_value_engine.py         # N值动态计算引擎
│   │   ├── gann_point_calculator.py  # 江恩点数换算体系
│   │   ├── tick_size_manager.py      # Tick Size合规管理
│   │   ├── market_isolation_engine.py # 市场隔离矩阵
│   │   ├── volatility_calculator.py  # VI波动率自适应（20日ATR/60日ATR）
│   │   ├── dynamic_position_engine.py # 动态仓位计算（6位小数精度）
│   │   ├── gap_detector.py          # 跳空检测器
│   │   ├── circuit_breaker_engine.py # 多级熔断引擎（5级状态机）
│   │   ├── reentry_gate.py          # 三重熔断闸门
│   │   ├── pyramid_manager.py       # 金字塔加仓管理器
│   │   ├── reverse_position.py      # 反转头寸管理器
│   │   ├── monthly_frequency_breaker.py # 月度频率熔断
│   │   ├── silent_period_manager.py  # 夜盘静默期管理
│   │   ├── capital_withdrawal_manager.py # 强制提现管理
│   │   ├── profit_ratio_checker.py   # 盈亏比前置筛选
│   │   ├── sector_exposure.py        # 板块敞口控制
│   │   ├── reserve_pool.py           # 备选池动态轮动
│   │   ├── performance_radar.py      # 绩效雷达图
│   │   └── extreme_event_handler.py  # 极端事件处理
│   │
│   │
│   ├── execution/                    # 交易执行层（14个文件）
│   │   ├── __init__.py
│   │   ├── base_executor.py          # 执行器抽象基类
│   │   ├── executor_factory.py       # 执行器工厂（懒加载）
│   │   ├── trading_gateway.py        # ★ 交易网关（账户模式/订单路由）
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
│   ├── analysis/                     # 分析层（10个文件）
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
│   ├── ai/                           # AI 层（5个文件）
│   │   ├── __init__.py
│   │   ├── base_ai_model.py          # AI 模型基类
│   │   ├── sklearn_model.py          # scikit-learn 模型
│   │   ├── lstm_model.py             # PyTorch LSTM 模型
│   │   └── kronos_adapter.py         # Kronos金融大模型适配器（内嵌，无需心跳）
│   │
│   ├── factors/                      # 因子层（4个文件）
│   │   ├── __init__.py
│   │   ├── factor_registry.py        # 因子注册中心
│   │   ├── factor_engine.py          # 因子计算引擎
│   │   └── builtin_factors.py        # 内置因子（33个）
│   │
│   ├── notification/                 # 通知层（4渠道）
│   │   ├── __init__.py
│   │   ├── base_notifier.py          # 通知基类
│   │   ├── notification_gateway.py   # 通知网关
│   │   ├── event_listener.py         # 事件监听器（集成实时推送）
│   │   ├── realtime_hub.py           # ★ 实时事件中心（WebSocket推送基础）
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
│   ├── models/                       # 数据模型（Pydantic，5个文件）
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
│   └── utils/                        # 工具函数（8个文件）
│       ├── __init__.py
│       ├── logger.py                 # 日志管理
│       ├── symbol_manager.py         # 代码规范管理器
│       ├── symbol_registry.py        # 品种注册表
│       ├── symbol_resolver.py        # 品种解析器
│       ├── helpers.py                # 辅助函数
│       ├── holiday_fetcher.py        # 节假日管理器
│       └── constants.py              # 常量定义（含17种K线周期）
│
├── strategies/                       # V9.5策略实现（基于白皮书第五章）
│   ├── __init__.py
│   ├── gann_base.py               # 江恩策略基类（集成tick_manager/gann_calculator）
│   ├── gann_long_rules.py         # 做多7规则（支撑、趋势确认、突破回调、脱缰野马、50%回撤、双底、衰竭缺口）
│   ├── gann_short_rules.py        # 做空4规则（阻力、趋势确认、突破追空、涨停反转）
│   ├── volume_strategy.py         # 成交量确认策略
│   ├── market_strength.py         # 市场强弱4阶段策略
│   ├── auto_optimizer.py          # 自动参数优化器
│   ├── market_adaptation.py       # 市场自适应模块
│   └── custom/                    # 用户自定义策略目录
│
├── model/                            # Kronos AI模型（内嵌，无需心跳）
│   ├── __init__.py
│   ├── module.py                     # BSQuantizer/Transformer 模块
│   └── kronos.py                     # KronosTokenizer/Kronos/KronosPredictor
│
├── cli/                              # ★ CLI命令行工具（12个命令）
│   ├── __init__.py
│   ├── __main__.py                   # 模块入口
│   ├── main.py                       # CLI主入口（子命令注册与分发）
│   └── commands/                     # 命令实现
│       ├── backtest.py               # 回测命令（V9.5策略+净值曲线图）
│       ├── kline.py                  # K线数据查询
│       ├── quote.py                  # 实时行情查询
│       ├── data_update.py            # 数据下载与更新
│       ├── strategy.py               # 策略管理（列表/状态）
│       ├── position.py               # 持仓查询
│       ├── order.py                  # 订单查询
│       ├── risk.py                   # 风控状态查询
│       ├── report.py                 # 报表管理（汇总/明细/绩效）
│       ├── config.py                 # 配置管理（参数/数据源/交易所）
│       └── trade.py                  # 交易管理（计划/仿真/信号/调度器）
│
└── main.py                           # ★ 统一入口（FastAPI + Vue3 SPA）
```

### CLI命令行工具说明

```bash
# 用法: python -m src.cli <command> [options]

# 数据查询
agiquant kline --symbol rb2510.SHFE -n 10          # K线数据
agiquant quote --symbols AU2506.SHFE               # 实时行情

# 策略回测
agiquant backtest --strategy s_v95_long_rule1_support --symbol rb2501 --start 2025-01-01 --end 2025-12-31
agiquant backtest --chart <task_id>                 # 生成净值曲线图
agiquant backtest --list                            # 列出所有V9.5策略

# 报表管理
agiquant report summary                             # 回测汇总统计
agiquant report trades --symbol rb2501              # 交易明细查询
agiquant report performance                         # 账户绩效报告

# 配置管理
agiquant config show                                # 系统配置概览
agiquant config list                                # 系统参数列表
agiquant config exchange                            # 交易所配置

# 交易管理
agiquant trade plan list                            # 交易计划列表
agiquant trade plan create --name "测试" --mode simulation --capital 100000
agiquant trade sim start --strategy <id> --symbol rb2501
agiquant trade sim chart <plan_id>                  # 生成净值曲线图
agiquant trade signal list                          # 待审批信号列表
agiquant trade scheduler status                     # 调度器状态

# 数据管理
agiquant data --task future_kline                   # 期货K线下载
agiquant data --task stock_kline                    # 股票K线下载

# 持仓/订单/风控
agiquant position list                              # 持仓列表
agiquant order list                                 # 订单列表
agiquant risk status                                # 风控状态
```


## 第五章：Vue3 前端模块详细结构

```
src/web/                               # ★ Vue3 管理后台前端（58个页面）
│
├── package.json                       # 前端依赖（Vue3/ElementPlus/ECharts/Pinia）
├── vite.config.js                     # Vite 构建配置（开发代理+生产构建）
├── index.html                         # SPA 入口 HTML
│
├── dist/                              # 构建产物（FastAPI 静态文件服务）
│   ├── index.html
│   └── assets/                        # JS/CSS 资源文件
│
└── src/
    ├── main.js                        # Vue3 应用入口（注册 ElementPlus/Pinia/Router）
    ├── App.vue                        # 根组件
    │
    ├── api/                           # API 封装层（3个文件）
    │   ├── request.js                 # Axios 实例 + JWT 拦截器 + 错误处理
    │   ├── auth.js                    # 认证 API（登录/刷新/获取用户）
    │   └── index.js                   # 管理后台 API 汇总（30+接口封装）
    │
    ├── router/                        # 路由配置
    │   └── index.js                   # 58 个页面路由 + 登录守卫
    │
    ├── stores/                        # Pinia 状态管理
    │   └── auth.js                    # 认证状态（JWT Token 持久化到 localStorage）
    │
    ├── layouts/                       # 布局组件
    │   └── AdminLayout.vue            # 管理后台布局（侧边栏+顶栏+内容区）
    │
    ├── views/                         # 页面组件（58个，14个子目录）
    │   ├── login/index.vue            # 登录页（JWT 认证 + SVG验证码）
    │   ├── dashboard/index.vue        # 仪表盘（统计卡片+收益曲线+资产配置）
    │   ├── market/                    # 行情中心
    │   │   ├── index.vue              # 实时行情（交易所Tab+分页+自选）
    │   │   ├── ai-analysis.vue        # AI智能解盘（Kronos + DeepSeek）
    │   │   └── ai-predict.vue         # AI预测（Kronos时序预测+置信区间）
    │   ├── kline/index.vue            # K线图表（ECharts蜡烛图+MA/MACD/RSI）
    │   ├── strategy/                  # 策略管理
    │   │   ├── index.vue              # 策略列表+启停控制
    │   │   ├── instance.vue           # 策略实例管理
    │   │   └── combo.vue              # 策略组合管理
    │   ├── backtest/index.vue         # 回测分析（任务创建+结果+详情）
    │   ├── optimizer/index.vue        # 参数优化（Optuna优化+历史记录）
    │   ├── portfolio/                 # 投资组合
    │   │   ├── index.vue              # 资产概览+权益曲线
    │   │   └── attribution.vue        # 归因分析（Brinson归因报告）
    │   ├── risk/                      # ★ V9.5风控管理
    │   │   ├── index.vue              # 风控规则管理+风险监控
    │   │   ├── dashboard.vue          # 风控仪表盘（N值/熔断/止损/板块敞口/雷达图）
    │   │   ├── circuit-breaker.vue    # 多级熔断管理
    │   │   └── withdrawal.vue         # 强制提现管理
    │   ├── report/                    # 报告中心
    │   │   ├── index.vue              # 报告列表
    │   │   ├── plan.vue               # 报告计划管理
    │   │   ├── plan-detail.vue        # 报告计划详情
    │   │   ├── account.vue            # 账户报告
    │   │   └── account-detail.vue     # 账户报告详情
    │   ├── trade/                     # 交易中心
    │   │   ├── plan.vue               # 交易计划
    │   │   ├── signal.vue             # 交易信号
    │   │   ├── template.vue           # 交易模板
    │   │   └── detail.vue             # 交易详情
    │   ├── config/                    # 配置中心
    │   │   ├── index.vue              # 系统配置展示
    │   │   ├── datasource.vue         # 数据源管理（列表+健康检测）
    │   │   ├── trading-interface.vue  # 交易接口管理
    │   │   ├── trading-interface-configs.vue # 交易接口配置
    │   │   ├── factors.vue            # 因子库（内置因子列表）
    │   │   ├── third-party.vue        # 第三方配置（凭证管理）
    │   │   └── ai-models.vue          # AI模型管理（外部模型，Kronos内嵌无需心跳）
    │   ├── monitor/                   # 监控中心
    │   │   ├── strategy.vue           # 策略监控
    │   │   ├── fund.vue               # 资金监控
    │   │   ├── notification.vue       # 通知监控
    │   │   ├── api.vue                # 接口监控（行情/交易状态矩阵）
    │   │   └── system.vue             # 系统监控（CPU/内存/磁盘/进程）
    │   └── system/                    # 系统管理
    │       ├── account.vue            # 资金账户管理
    │       ├── order.vue              # 订单管理（列表+状态）
    │       ├── position.vue           # 持仓管理（快照+浮动盈亏）
    │       ├── audit.vue              # 审计日志（操作记录查询）
    │       ├── user.vue               # 用户管理
    │       └── role.vue               # 角色权限管理
    │
    ├── components/                    # 公共组件
    │   └── (预留扩展)
    │
    └── styles/                        # 全局样式
        └── index.css                  # 涨跌颜色定义
```

### 5.1 前端页面统计

| 目录 | 页面数 | 说明 |
|------|:------:|------|
| login | 1 | 登录页 |
| dashboard | 1 | 仪表盘 |
| market | 3 | 行情中心、AI分析、AI预测 |
| kline | 1 | K线图表 |
| strategy | 5 | 策略管理、实例、工坊、导出、组合 |
| backtest | 1 | 回测分析 |
| optimizer | 1 | 参数优化 |
| portfolio | 2 | 投资组合、归因分析 |
| risk | 2 | 风控规则、熔断管理 |
| report | 5 | 报告中心、计划、详情、账户报告 |
| trade | 4 | 交易计划、信号、模板、详情 |
| config | 7 | 配置中心、数据源、交易接口×2、因子、第三方、AI模型 |
| monitor | 5 | 策略、资金、通知、接口、系统监控 |
| system | 6 | 账户、订单、持仓、审计、用户、角色 |
| **总计** | **44个主页面 + 14个子页面 = 58个页面** | |

> **注意**：Kronos 为内嵌预测模型（类似K线预测方法），属于内部功能模块，**不需要心跳检查**。AI模型管理页面仅管理外部模型（DeepSeek、OpenAI 等）。


## 第六章：脚本目录（sh/）详细结构

```
sh/
├── agiquant.sh                       # ★ 统一服务管理脚本（FastAPI + Vue3 SPA）
├── agiquant-cli.sh                   # 命令行快捷工具
├── django.sh                         # Django 服务管理脚本（保留兼容）
├── init_db.py                        # 数据库初始化
├── add_license_header.py             # 许可证头添加脚本
├── sync_futures_config.sh            # 期货配置同步脚本
└── run_all_tests.sh                  # 全量测试运行脚本
```

> **说明**：`src/admin/` Django 模块已移除。用户认证已迁移至 `src/auth/`（FastAPI + SQLAlchemy + JWT）。管理后台 UI 完全使用 Vue3 SPA。


## 第六章附：工具目录（tools/）— 已移除

> `tools/` 目录已整体移除。该目录原包含仿真交易运维脚本和行情数据工具包，因运维脚本存在硬编码密钥安全隐患（`AITRADING_MASTER_KEY`、`JWT_SECRET` 等），已全部清理。行情数据下载功能通过 `src/core/data/` 数据源适配器统一管理。


## 第七章：文档目录（docs/）详细结构

```
docs/
├── 01-核心文档/
│   ├── AgiQuant 系统设计与需求规格说明书.md
│   ├── AgiQuant 后端架构与核心模块说明书.md
│   ├── AgiQuant 前端功能设计说明书 .md
│   ├── AgiQuant 工程目录与代码结构说明书.md
│   ├── AgiQuant API接口文档.md
│   ├── AgiQuant 本地K线数据使用规范.md
│   ├── AgiQuant 交易规则白皮书.md
│   ├── AgiQuant 数据源与交易接口功能清单及配置使用说明.md
│   └── AgiQuant 完整测试体系文档.md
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
│   └── d/                            # 日线数据（按交易所/子目录组织）
├── last/                             # 最后交易日数据
├── equity/                           # 分红送股数据
├── main/                             # 主力合约数据
└── original/                         # 原始数据目录（从交易所下载的原始文件）
```


## 第十章：文件统计

| 目录 | 文件数 | 说明 |
|------|:------:|------|
| src/api/ | 31 | API 路由端点 |
| src/config/ | 8 | 配置层 |
| src/core/data/ | 33 | 数据源层（17个适配器+本地数据模块8个文件） |
| src/core/backtest/ | 11 | 回测引擎 |
| src/core/strategy/ | 19 | 策略引擎（含V9.5信号路由+交易管道+调度器） |
| src/core/risk/ | 22 | ★ V9.5风控引擎（N值/江恩点/熔断/跳空/闸门等） |
| src/core/execution/ | 14 | 交易执行层 |
| src/core/analysis/ | 10 | 分析层 |
| src/core/ai/ | 5 | AI 层（sklearn/LSTM/Kronos） |
| src/core/factors/ | 4 | 因子层（33个因子） |
| src/core/notification/ | 9 | 通知层（4渠道） |
| src/core/其他 | ~18 | 模型/存储/账户/安全/工具 |
| src/strategies/ | 9 | ★ V9.5策略（做多7规则+做空4规则+成交量+市场强弱+优化+适应） |
| src/model/ | 3 | Kronos AI模型（内嵌，无需心跳） |
| src/auth/ | 4 | 用户认证模块 |
| src/web/ | 58+ | Vue3 前端（44个页面组件） |
| sh/ | 7 | 脚本文件 |
| docs/ | 40+ | 文档文件 |
| db/ | 2 | 数据库脚本 |
| 根目录 | 9 | 配置文件 |
| **总计** | **300+** | |


## 第十一章：版本变更说明

| 变更项 | V2.x | V3.0 | 说明 |
|--------|:----:|:----:|------|
| Django Admin | 存在 | 已移除 | `src/admin/` 目录移除，认证迁移至 `src/auth/` |
| 前端页面数 | 24个 | 58个 | 新增 trade/monitor/report 等模块 |
| 数据适配器 | 14个 | 14个 | 新增 builtin_adapter 替代 simulated_adapter |
| 数据源子目录 | `simulated_data/` | `local_data/` | 重命名，新增 kline_convert/kline_download/main_future/equity_update |
| 执行器 | 8个 | 8个 | 新增 trading_gateway.py |
| API 文件 | 28个 | 31个 | 新增 dependencies.py |
| 配置层 | 5个文件 | 8个文件 | 新增 admin_settings.py、openctp_dc_sync.py |
| 工具层 | 6个文件 | 8个文件 | 新增 symbol_resolver.py |
| Kronos 状态 | 有心跳检查 | 无心跳检查 | Kronos 为内嵌预测模型，不需要心跳 |


## 第十二章：关键路径说明

| 项目 | 路径 |
|------|------|
| **统一入口** | `src/main.py` |
| **认证模块** | `src/auth/` |
| **API 路由聚合** | `src/api/v1_api.py` |
| **管理后台 API** | `src/api/admin_api.py` |
| **认证 API** | `src/api/auth_api.py` |
| **行情网关** | `src/core/data/market_data_gateway.py` |
| **交易网关** | `src/core/execution/trading_gateway.py` |
| **数据库会话** | `src/core/storage/session.py` |
| **配置加载** | `src/config/settings.py` |
| **策略基类** | `src/core/strategy/base_strategy.py` |
| **策略实现** | `src/strategies/` |
| **本地数据模块** | `src/core/data/local_data/` |
| **Kronos 模型** | `src/model/kronos.py` |
| **Kronos 适配器** | `src/core/ai/kronos_adapter.py` |
| **统一脚本** | `sh/agiquant.sh` |
| **数据库初始化** | `sh/init_db.py` |
| **数据根目录** | `data/` |
| **前端入口** | `src/web/src/main.js` |


## 第十三章：配置项说明

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DATABASE_URL` | `sqlite:///data/trading.db` | 数据库连接 |
| `AITRADING_MASTER_KEY` | - | AES-256-GCM 主密钥 |
| `JWT_SECRET` | - | JWT 密钥（认证） |
| `DATA_ROOT` | `data/` | 数据存储根目录 |
| `STRATEGY_PLUGIN_DIR` | `src/strategies` | 策略插件目录 |
| `FASTAPI_BASE_URL` | `http://localhost:8000/api/v1` | FastAPI 服务地址 |


## 第十四章：版本记录

| 版本 | 日期 | 说明 |
|------|------|------|
| V1.0 | 2026-06-26 | 初始合并版本 |
| V1.1 | 2026-06-26 | 修正 views.py/URL/shell/文档文件名 |
| V2.0 | 2026-06-27 | 更新 Django Admin 描述 |
| V2.1 | 2026-06-27 | 补充版本变更说明 |
| V3.0 | 2026-06-28 | ★ 重大修正：移除 Django Admin、更新前端58页面、local_data目录、Kronos无需心跳、修正文件统计 |
| **V3.1** | **2026-07-03** | ★ 修正：data/original/目录、data_checker.py/data_date_mgr.py文件、sh/脚本更新至7个、修正文件统计、数据下载使用requests（无Playwright）；安全清理：移除tools/目录（含硬编码密钥的运维脚本及行情工具包） |


**文档结束**
