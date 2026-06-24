# AgiQuant — 工程目录与文件结构说明书

**版本：V6.1**
**制定日期：2026年6月19日**
**更新日期：2026年6月24日**
**项目名称：AgiQuant（吉宽）**


## 第一章：工程概览

AgiQuant 是基于江恩（W.D. Gann）交易理论的AI量化交易系统。
本说明书详细描述了 V5.3.0 版本的完整工程目录结构与文件功能。

**工程根目录**：`agiquant/`

**技术栈升级说明**：
- Web 控制台已从传统 HTML 模板升级为 **Vue 3 + TypeScript + Vite** 现代前端架构
- 新增完整的用户认证系统（JWT Token）
- 新增实时行情 WebSocket 接口
- 策略实例管理功能独立化
- 风险管理模块增强
- **内置数据源更名为模拟数据源，历史数据支持仿真加工，实时行情完全自包含**


## 第二章：根目录结构

```
agiquant/
│
├── src/                              # 源码根目录
├── test/                             # 测试目录
├── sh/                               # 脚本目录
├── docs/                             # 文档目录
├── db/                               # 数据库脚本目录
├── data/                             # 运行时数据目录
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


## 第三章：源码目录（src/）详细结构

```
src/
│
├── api/                              # API 接口层（26个文件）
│   ├── __init__.py
│   ├── v1_api.py                     # API v1 路由聚合
│   ├── auth_api.py                   # 用户认证 API
│   ├── portfolio_api.py              # 投资组合 API
│   ├── strategy_api.py               # 策略管理 API
│   ├── strategy_instance_api.py      # 策略实例管理 API
│   ├── custom_strategy_api.py        # ★ 自定义策略 API（在线开发）
│   ├── config_api.py                 # 配置管理 API
│   ├── config_status_api.py          # 配置状态 API（13数据源+8交易接口）
│   ├── optimizer_api.py              # 参数优化 API
│   ├── attribution_api.py            # 归因分析 API
│   ├── report_api.py                 # 报告生成 API
│   ├── backtest_api.py               # 回测 API
│   ├── backtest_engine_api.py        # 回测引擎 API
│   ├── symbol_api.py                 # 代码规范 API
│   ├── fee_api.py                    # 费用计算 API
│   ├── account_api.py                # 账户管理 API
│   ├── market_api.py                 # 市场行情 API（17种K线周期）
│   ├── ws_market_api.py              # WebSocket 行情 API
│   ├── order_api.py                  # 订单管理 API
│   ├── position_api.py               # 持仓管理 API
│   ├── risk_api.py                   # 风险管理 API（含熔断）
│   ├── third_party_config_api.py     # 第三方配置 API
│   ├── notification_api.py           # ★ 消息通知 API
│   ├── export_api.py                 # ★ 策略导出 API
│   ├── factor_api.py                 # ★ 因子库管理 API
│   ├── audit_api.py                  # ★ 审计日志 API
│   ├── health_api.py                 # ★ 系统健康检查 API
│   └── dependencies.py               # FastAPI 依赖注入（含权限校验）
│
├── config/                           # 配置层
│   ├── __init__.py
│   ├── settings.py                   # ★ 应用配置（含 HISTORY_DATA_SIMULATION_ENABLED）
│   ├── trading_hours.py              # 交易时段管理
│   ├── futures_config_manager.py     # 期货配置管理器
│   ├── fee_calculator.py             # 费用计算器
│   └── config_center.py              # 配置中心（数据源路由）
│
├── core/                             # 核心业务逻辑
│   ├── __init__.py
│   │
│   ├── data/                         # 数据源层（模拟数据源 + 第三方适配器）
│   │   ├── __init__.py
│   │   ├── base_data_source.py       # 数据源抽象基类
│   │   ├── data_source_factory.py    # ★ 数据源工厂（simulated 为默认）
│   │   ├── data_source_health.py     # 数据源健康检查
│   │   ├── simulated_adapter.py      # ★ 模拟数据源适配器（原builtin_adapter）
│   │   ├── simulated_data/           # ★ 模拟数据模块
│   │   │   ├── __init__.py
│   │   │   ├── data_loader.py        # 本地K线加载器（仅用于特征提取）
│   │   │   ├── data_simulator.py     # ★ K线仿真引擎（核心新增）
│   │   │   ├── data_generator.py     # 模拟数据生成器（备用模板）
│   │   │   ├── data_writer.py        # CSV数据写入器
│   │   │   └── realtime_simulator.py # ★ 实时行情仿真器（完全自包含，无网络依赖）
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
│   │   ├── portfolio_backtest.py     # ★ 组合回测引擎
│   │   ├── slippage_model.py         # 动态滑点模型
│   │   ├── backtest_compare.py       # 回测对比功能
│   │   ├── data_loader.py            # 回测数据加载器
│   │   ├── bar_generator.py          # ★ K线生成器（17种周期）
│   │   ├── event_bus.py              # 事件总线
│   │   ├── order_executor.py         # 订单执行器
│   │   └── position_manager.py       # 持仓管理器
│   │
│   ├── strategy/                     # 策略引擎
│   │   ├── __init__.py
│   │   ├── signals.py                # 信号检测器
│   │   ├── signal_confirmer.py       # ★ 信号确认器（含AI确认）
│   │   ├── risk_manager.py           # 风险管理器
│   │   ├── daily_risk_manager.py     # 日内风控管理器
│   │   ├── trade_engine.py           # 交易引擎
│   │   ├── auto_trader.py            # 自动开仓引擎
│   │   ├── strategy_manager.py       # 策略管理器
│   │   ├── strategy_params.py        # 策略参数管理器
│   │   ├── base_strategy.py          # 策略基类
│   │   ├── plugin_loader.py          # 策略插件加载器（热加载）
│   │   ├── plugin_manager.py         # 策略插件管理器
│   │   ├── strategy_ensemble.py      # ★ 多策略组合运行器
│   │   └── hot_loader.py             # ★ 热部署加载器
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
│   │   ├── report_generator.py       # ★ 报告生成器（专业级）
│   │   ├── risk_metrics.py           # ★ 高级风险指标
│   │   ├── brinson_attribution.py    # ★ Brinson归因模型
│   │   ├── monthly_heatmap.py        # ★ 月度收益热力图
│   │   ├── symbol_scanner.py         # ★ 品种扫描器
│   │   ├── symbol_pool.py            # ★ 品种池管理器
│   │   └── factor_evaluator.py       # ★ 因子评估器
│   │
│   ├── optimizer/                    # 优化层
│   │   ├── __init__.py
│   │   ├── strategy_optimizer.py     # 策略参数优化器
│   │   └── portfolio_optimizer.py    # ★ 组合优化器
│   │
│   ├── ai/                           # AI 层
│   │   ├── __init__.py
│   │   ├── base_ai_model.py          # AI 模型基类
│   │   ├── sklearn_model.py          # scikit-learn 模型
│   │   ├── lstm_model.py             # PyTorch LSTM 模型
│   │   └── kronos_adapter.py         # ★ Kronos金融大模型适配器
│   │
│   ├── factors/                      # ★ 因子层（新增）
│   │   ├── __init__.py
│   │   ├── factor_registry.py        # ★ 因子注册中心
│   │   ├── factor_engine.py          # ★ 因子计算引擎
│   │   └── builtin_factors.py        # ★ 内置因子（33个）
│   │
│   ├── notification/                 # ★ 通知层（新增）
│   │   ├── __init__.py
│   │   ├── base_notifier.py          # ★ 通知基类
│   │   ├── notification_gateway.py   # ★ 通知网关
│   │   ├── event_listener.py         # ★ 事件监听器
│   │   └── notifiers/
│   │       ├── wecom_notifier.py     # ★ 企业微信
│   │       ├── dingtalk_notifier.py  # ★ 钉钉
│   │       ├── email_notifier.py     # ★ 邮件
│   │       └── sms_notifier.py       # ★ 短信
│   │
│   ├── sandbox/                      # ★ 沙箱层（新增）
│   │   ├── __init__.py
│   │   └── docker_sandbox.py         # ★ Docker容器沙箱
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
│   │   ├── database.py               # 数据库管理器（ORM）
│   │   └── orm/                      # ORM 模型
│   │       ├── __init__.py
│   │       ├── models.py             # ORM 表定义（15+张表）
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
│       ├── logger.py                 # 日志管理（含脱敏）
│       ├── symbol_manager.py         # 代码规范管理器
│       ├── symbol_registry.py        # 品种注册表
│       ├── helpers.py                # 辅助函数
│       ├── holiday_fetcher.py        # 节假日管理器
│       ├── constants.py              # 常量定义（含17种K线周期）
│       └── rate_limit.py             # ★ API限流器
│
├── strategies/                       # ★ 策略实现（用户自定义）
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
│   └── custom/                       # ★ 用户自定义策略目录（热加载）
│
├── model/                            # ★ Kronos AI模型
│   ├── __init__.py
│   ├── module.py                     # BSQuantizer/Transformer
│   └── kronos.py                     # KronosTokenizer/Kronos/KronosPredictor
│
├── web/                              # ★ Web 控制台（Vue 3 + TypeScript）
│   ├── index.html                    # 入口 HTML
│   ├── package.json                  # Node.js 依赖
│   ├── vite.config.ts                # Vite 构建配置
│   ├── tsconfig.json                 # TypeScript 配置
│   ├── unocss.config.ts              # UnoCSS 原子化CSS配置
│   ├── Dockerfile                    # Docker 构建文件
│   ├── nginx.conf.example            # Nginx 配置示例
│   ├── start.sh                      # 启动脚本
│   ├── README.md                     # Web 项目说明
│   ├── ARCHITECTURE.md               # 架构说明
│   ├── COMPARISON.md                 # 新旧架构对比
│   ├── DEPLOYMENT.md                 # 部署指南
│   ├── INDEX.md                      # 索引文档
│   ├── PROJECT_SUMMARY.md            # 项目总结
│   ├── QUICKSTART.md                 # 快速开始
│   ├── src/                          # 前端源码
│   │   ├── main.ts                   # 应用入口
│   │   ├── App.vue                   # 根组件
│   │   ├── router/                   # 路由配置
│   │   │   └── index.ts
│   │   ├── store/                    # Pinia 状态管理（10个模块）
│   │   │   ├── index.ts
│   │   │   └── modules/
│   │   │       ├── user.ts
│   │   │       ├── market.ts
│   │   │       ├── strategy.ts
│   │   │       ├── backtest.ts
│   │   │       ├── portfolio.ts
│   │   │       ├── order.ts
│   │   │       ├── risk.ts
│   │   │       ├── account.ts
│   │   │       ├── watchlist.ts
│   │   │       └── notification.ts
│   │   ├── api/                      # API 封装（16个文件）
│   │   │   ├── account.ts
│   │   │   ├── attribution.ts
│   │   │   ├── auth.ts
│   │   │   ├── backtest.ts
│   │   │   ├── config.ts
│   │   │   ├── fee.ts
│   │   │   ├── optimizer.ts
│   │   │   ├── portfolio.ts
│   │   │   ├── report.ts
│   │   │   ├── risk.ts
│   │   │   ├── strategy.ts
│   │   │   ├── symbol.ts
│   │   │   ├── trading.ts
│   │   │   ├── notification.ts
│   │   │   ├── export.ts
│   │   │   └── factor.ts
│   │   ├── views/                    # 页面视图（20个页面）
│   │   │   ├── login/                # 登录页
│   │   │   ├── dashboard/            # 仪表盘
│   │   │   ├── market/               # 行情中心 + K线图
│   │   │   ├── strategy/             # 策略管理 + 策略实例 + 策略工坊
│   │   │   ├── backtest/             # 回测分析 + 组合回测
│   │   │   ├── attribution/          # 归因分析
│   │   │   ├── report/               # 报告中心
│   │   │   ├── config/               # 配置中心
│   │   │   ├── account/              # 账户管理
│   │   │   ├── trading/              # 订单管理
│   │   │   ├── risk/                 # 风险控制 + 熔断管理
│   │   │   ├── portfolio/            # 投资组合
│   │   │   ├── system/               # 系统设置 + 用户管理 + 健康检查 + 审计日志
│   │   │   ├── notification/         # 消息中心
│   │   │   └── factors/              # 因子库管理 + 因子评估
│   │   ├── layout/                   # 布局组件
│   │   │   └── index.vue
│   │   ├── components/               # 公共组件（9个）
│   │   │   ├── Chart/                # LineChart/PieChart/KlineChart/MonthlyHeatmap
│   │   │   ├── Layout/               # Sidebar/Header
│   │   │   └── Common/               # StatCard/Loading/Empty/NotificationBell
│   │   ├── composables/              # ★ 可组合函数
│   │   │   ├── useWebSocket.ts
│   │   │   ├── useIdempotent.ts
│   │   │   └── usePermission.ts
│   │   ├── directives/               # ★ 自定义指令
│   │   │   └── permission.ts
│   │   ├── types/                    # TypeScript 类型定义
│   │   │   ├── auto-imports.d.ts
│   │   │   └── components.d.ts
│   │   └── utils/                    # 工具函数
│   │       ├── request.ts
│   │       └── permission.ts
│   └── ...                           # 其他配置文件
│
├── uni_app/                          # uni-app 移动端
│   ├── api_gateway.py                # 服务端适配层（FastAPI 路由）
│   └── project/                      # uni-app 项目
│       ├── App.vue
│       ├── main.js
│       ├── manifest.json
│       ├── pages.json
│       ├── uni.scss
│       ├── package.json
│       ├── components/
│       ├── api/
│       ├── store/
│       ├── utils/
│       ├── static/
│       └── pages/
│
└── main.py                           # 应用入口
```


## 第四章：测试目录（test/）详细结构

```
test/
├── __init__.py
├── test_signals.py                   # 信号检测器测试
├── test_symbol_manager.py            # 代码管理器测试
├── test_plugin_loader.py             # 策略插件加载测试
└── run_all_tests.py                  # 测试运行入口
```


## 第五章：脚本目录（sh/）详细结构

```
sh/
├── manage.sh                         # 统一服务管理脚本（主入口）
├── agiquant.sh                       # 后端服务管理脚本
├── web.sh                            # 前端服务管理脚本
├── verify.sh                         # 功能验证脚本
├── backup.sh                         # 数据备份脚本
├── init_db.py                        # 数据库初始化
├── import_config.py                  # 配置导入
├── init_third_party_configs.py       # 第三方配置初始化
├── add_license_header.py             # 批量添加许可证头
└── README.md                         # 脚本使用说明
```


## 第六章：文档目录（docs/）详细结构

```
docs/
├── 01-核心文档/
│   ├── AgiQuant 本地K线数据使用规范.md
│   ├── AgiQuant 工程目录与文件结构说明书.md  # ★ 本文件
│   ├── AgiQuant 吉宽 — 项目名称说明.md
│   ├── AgiQuant 交易规则白皮书.md
│   ├── AgiQuant 量化交易平台前后端详细功能清单.md
│   ├── AgiQuant 量化交易系统 前后端功能使用说明书.md
│   └── AgiQuant 数据源与交易接口功能清单及配置使用说明.md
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


## 第七章：数据库脚本目录（db/）详细结构

```
db/
├── schema.sql                        # 手动建表脚本（备用）
└── alembic.ini                       # Alembic 配置文件
```


## 第八章：数据目录（data/）详细结构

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


## 第九章：文件统计

| 目录 | 文件数 | 说明 |
|------|:------:|------|
| src/api/ | 26 | ★ API 路由 |
| src/config/ | 5 | 配置层（含 HISTORY_DATA_SIMULATION_ENABLED） |
| src/core/data/ | 24 | 模拟数据源 + 第三方适配器 |
| src/core/backtest/ | 10 | ★ 回测引擎（+组合回测） |
| src/core/strategy/ | 14 | ★ 策略引擎（+策略组合+热加载） |
| src/core/execution/ | 13 | 交易执行器 |
| src/core/analysis/ | 10 | ★ 分析模块（+风险指标+Brinson+扫描器） |
| src/core/optimizer/ | 3 | ★ 优化模块（+组合优化） |
| src/core/ai/ | 5 | ★ AI模块（+Kronos适配器） |
| src/core/factors/ | 4 | ★ 因子模块（新增） |
| src/core/notification/ | 8 | ★ 通知模块（新增） |
| src/core/sandbox/ | 2 | ★ 沙箱模块（新增） |
| src/core/models/ | 4 | 数据模型 |
| src/core/storage/ | 5 | 存储层 + ORM + Repository |
| src/core/account/ | 2 | 账户管理 |
| src/core/security/ | 2 | 安全模块 |
| src/core/utils/ | 7 | 工具函数（+限流器） |
| **src/strategies/** | **21** | ★ 20个策略 + custom目录 |
| **src/model/** | **3** | ★ Kronos AI模型 |
| src/web/src/api/ | 16 | ★ 前端API封装 |
| src/web/src/views/ | 20 | ★ 前端页面视图 |
| src/web/src/store/ | 11 | ★ Pinia状态管理 |
| src/web/src/components/ | 9 | ★ 公共组件 |
| src/web/src/composables/ | 3 | ★ 可组合函数 |
| src/web/src/directives/ | 1 | ★ 自定义指令 |
| src/uni_app/ | 20+ | uni-app 移动端 |
| test/ | 4 | 测试文件 |
| sh/ | 10 | ★ 脚本文件 |
| docs/ | 42 | 文档文件 |
| db/ | 2 | 数据库脚本 |
| 根目录 | 9 | 配置文件 |

**总计：约 310+ 个文件**

**版本对比（V6.0 → V6.1）**：
| 变更项 | V6.0 | V6.1 | 说明 |
|--------|:----:|:----:|------|
| 数据源名称 | `builtin` | `simulated` | 更名 |
| 适配器文件 | `builtin_adapter.py` | `simulated_adapter.py` | 重命名 |
| 数据模块目录 | `builtin_data/` | `simulated_data/` | 重命名 |
| 实时行情来源 | 腾讯/新浪API | 完全自包含仿真 | 移除网络依赖 |
| 历史数据模式 | 直接返回原始CSV | 可配置仿真加工 | 新增配置开关 |
| 新增文件 | — | `data_simulator.py` | K线仿真引擎 |
| 删除文件 | `realtime_fetcher.py` | — | 不再使用 |


## 第十章：关键路径说明

| 项目 | 路径 |
|------|------|
| **应用入口** | `src/main.py` |
| **API 路由** | `src/api/v1_api.py` |
| **认证 API** | `src/api/auth_api.py` |
| **配置加载** | `src/config/settings.py` |
| **模拟数据源** | `src/core/data/simulated_adapter.py` |
| **K线仿真引擎** | `src/core/data/simulated_data/data_simulator.py` |
| **数据库 ORM** | `src/core/storage/orm/models.py` |
| **策略基类** | `src/core/strategy/base_strategy.py` |
| **策略实现** | `src/strategies/` |
| **自定义策略** | `src/strategies/custom/` |
| **Kronos模型** | `src/model/kronos.py` |
| **因子注册中心** | `src/core/factors/factor_registry.py` |
| **通知网关** | `src/core/notification/notification_gateway.py` |
| **统一脚本** | `sh/manage.sh` |
| **Web 前端入口** | `src/web/index.html` |
| **Web 主应用** | `src/web/src/main.ts` |
| **Web 路由配置** | `src/web/src/router/index.ts` |
| **数据根目录** | `data/`（可配置 `DATA_ROOT`） |
| **日志目录** | `~/dev/app/logs/` |
| **PID 文件** | `~/dev/app/run/agiquant.pid` |


## 第十一章：配置项说明

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `HISTORY_DATA_SIMULATION_ENABLED` | `true` | 历史数据仿真开关。`true`=仿真加工（合规，不可逆），`false`=原始CSV（开发测试） |
| `SIMULATED_DATA_COMPLIANT_MODE` | `true` | 模拟数据源合规模式（由上方开关控制） |
| `DATA_ROOT` | `data/` | 数据存储根目录 |
| `STRATEGY_PLUGIN_DIR` | `src/strategies` | 策略插件目录 |


## 第十二章：版本记录

| 版本 | 日期 | 说明 |
|------|------|------|
| V1.0 | 2026-06-15 | 初始版本 |
| V2.0 | 2026-06-19 | 目录结构规范化，新增内置数据源、事件驱动回测、插件式策略 |
| V3.0 | 2026-06-23 | 策略目录从 `src/core/strategy/plugins/` 迁移到 `src/strategies/` |
| V4.0 | 2026-06-23 | Web控制台升级为Vue3+TypeScript架构 |
| V5.0 | 2026-06-23 | 新增通知模块、因子模块、沙箱模块、Kronos AI模型 |
| V6.0 | 2026-06-23 | 全功能版：组合回测、多策略组合、品种扫描、RBAC权限、17种K线周期 |
| **V6.1** | **2026-06-24** | ★ **内置数据源更名为模拟数据源**；历史数据支持仿真加工（合规）；实时行情完全自包含（移除腾讯/新浪接口）；新增 `HISTORY_DATA_SIMULATION_ENABLED` 配置开关 |


**文档结束**
