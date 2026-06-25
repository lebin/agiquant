# AgiQuant 后端功能模块与核心业务流程说明书

**文档版本**：V2.0
**制定日期**：2026年6月25日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0
**技术方案**：FastAPI + FastAPI-Amis-Admin


## 第一章：文档概述

### 1.1 编写目的

本文档全面、系统地阐述 AgiQuant 量化交易系统后端的功能模块、核心业务流程和架构设计。**V2.0 版本基于 FastAPI-Amis-Admin 方案重构前端管理界面，后端核心业务逻辑保持不变**，仅用户认证与权限管理模块采用 FastAPI-Amis-Admin 内置方案。

### 1.2 适用范围

本文档适用于系统开发者、架构师、测试工程师和运维工程师，用于理解系统架构、核心流程和模块职责。

### 1.3 关键变更说明

| 变更项 | 旧方案 | 新方案 |
|--------|--------|--------|
| 用户认证 | 自研 JWT + HttpOnly Cookie | FastAPI-Amis-Admin 内置认证 |
| 用户存储 | 内存字典 `USERS_DB` | FastAPI-Amis-Admin 数据库用户表 |
| 权限管理 | 手动 `require_permission` | FastAPI-Amis-Admin 内置 RBAC |
| 前端框架 | Vue 3 + TypeScript | FastAPI-Amis-Admin（Amis） |
| 前端部署 | 独立服务 | 挂载在 FastAPI 同一进程 |


## 第二章：系统架构总览

### 2.1 分层架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             用户层 (User Layer)                             │
│                    Web控制台  │  手机App  │  小程序                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                             接入层 (Access Layer)                           │
│              REST API (FastAPI)  │  WebSocket  │  统一认证                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                             业务层 (Business Layer)                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐             │
│  │ 策略引擎 │ │ 回测引擎 │ │ 执行引擎 │ │ 风控引擎 │ │ 分析引擎 │             │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘             │
├─────────────────────────────────────────────────────────────────────────────┤
│                             数据层 (Data Layer)                             │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 存储层   │ │ 缓存层   │ │ 因子库   │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                             集成层 (Integration Layer)                      │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 交易接口 │ │ 通知渠道 │ │ AI模型   │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心设计原则

| 原则 | 说明 |
|------|------|
| **懒加载** | 第三方适配器仅在首次调用时初始化 |
| **安全导入** | 缺少依赖包仅警告，不阻断系统启动 |
| **插件化** | 策略、数据源、交易接口均可插拔扩展 |
| **多租户隔离** | 所有数据表包含 `user_id`，用户数据完全隔离 |
| **配置即代码** | 环境变量管理所有配置，敏感信息加密存储 |
| **乐观锁** | 关键资源使用 `version` 字段防并发 |

### 2.3 技术栈

| 层级 | 技术 | 版本 | 说明 |
|------|------|------|------|
| Web框架 | FastAPI | 0.115.0+ | 高性能异步API框架 |
| Admin框架 | FastAPI-Amis-Admin | 最新 | 管理后台 + 权限管理 |
| ASGI服务器 | Uvicorn | 0.30.0+ | 标准ASGI服务器 |
| ORM | SQLAlchemy | 2.0.36+ | 支持同步/异步双模式 |
| 数据库 | SQLite/MariaDB/PostgreSQL | - | 开发/生产灵活切换 |
| 数据处理 | Pandas/NumPy | 2.2.0+/2.0.0+ | K线数据处理和分析 |
| 回测 | VectorBT | 0.25.0+ | 向量化高速回测 |
| 优化 | Optuna | 3.6.0+ | 贝叶斯参数优化 |
| 日志 | Loguru | 0.7.2+ | 结构化日志+脱敏 |
| 加密 | cryptography | 43.0.0+ | AES-256-GCM |


## 第三章：应用入口与配置层

### 3.1 应用入口（src/main.py）

**职责**：FastAPI 应用创建、路由注册、中间件配置、DashGo 前端挂载

**核心逻辑**：
1. 创建 FastAPI 应用
2. CORS 中间件配置
3. 注册 API 路由（v1 + auth + WebSocket）
4. 挂载 DashGo 前端（FastAPI-Amis-Admin）
5. 健康检查接口

**设计要点**：
- 启动时不加载任何第三方数据源 SDK
- 所有适配器采用懒加载
- 健康检查不依赖外部服务

### 3.2 配置管理（src/config/）

| 文件 | 职责 | 核心配置项 |
|------|------|------------|
| `settings.py` | 环境变量加载 | 数据库、日志、策略参数、第三方API密钥 |
| `config_center.py` | 数据源/交易接口路由 | 按品种动态切换数据源 |
| `trading_hours.py` | 交易时段管理 | 各市场交易时段、节假日判断 |
| `fee_calculator.py` | 费用计算 | 股票佣金/印花税、期货手续费/保证金 |
| `futures_config_manager.py` | 期货配置 | 保证金率、手续费、合约乘数 |


## 第四章：API 接口层

### 4.1 API 模块总览（29个模块）

| 模块 | 文件 | 核心功能 |
|------|------|----------|
| 认证 | `auth_api.py` | 登录/登出/刷新Token/验证码 |
| 投资组合 | `portfolio_api.py` | 组合概览/权益曲线/持仓 |
| 策略管理 | `strategy_api.py` | 策略列表/启停/参数 |
| 策略实例 | `strategy_instance_api.py` | 实例CRUD/激活/回测 |
| 自定义策略 | `custom_strategy_api.py` | 在线编辑/验证/部署 |
| 配置管理 | `config_api.py` | 数据源/交易接口切换 |
| 配置状态 | `config_status_api.py` | 13数据源+8交易接口状态 |
| 第三方配置 | `third_party_config_api.py` | 加密配置管理 |
| 行情数据 | `market_api.py` | K线/分时/Tick数据 |
| WebSocket | `ws_market_api.py` | 实时行情推送 |
| 订单管理 | `order_api.py` | 创建/撤单/查询（幂等） |
| 持仓管理 | `position_api.py` | 持仓查询/同步 |
| 风控管理 | `risk_api.py` | 规则管理/熔断/监控 |
| 回测 | `backtest_api.py` | 回测执行/结果查询 |
| 参数优化 | `optimizer_api.py` | Optuna优化/组合优化 |
| 归因分析 | `attribution_api.py` | Brinson/品种/信号归因 |
| 报告生成 | `report_api.py` | 多格式报告/定时报告 |
| 通知管理 | `notification_api.py` | 消息列表/已读/配置 |
| 因子管理 | `factor_api.py` | 因子列表/评估/注册 |
| 审计日志 | `audit_api.py` | 日志查询/导出 |
| 健康检查 | `health_api.py` | 组件健康状态 |
| 策略导出 | `export_api.py` | JSON/Backtrader/vnpy/miniQMT |
| 账户管理 | `account_api.py` | 账户CRUD/同步余额/同步持仓 |
| 费用计算 | `fee_api.py` | 交易费用/保证金计算 |
| 品种管理 | `symbol_api.py` | 品种列表/搜索/统计 |
| 归因分析 | `attribution_api.py` | 多维度绩效归因 |
| 报告生成 | `report_api.py` | 报告生成/下载/定时 |
| 消息通知 | `notification_api.py` | 消息管理/配置 |
| 因子管理 | `factor_api.py` | 因子库管理 |

### 4.2 认证模块（auth_api.py）- 适配新方案

**变更说明**：用户认证由 FastAPI-Amis-Admin 内置处理，本模块仅保留验证码生成接口和登录页面路由。

**保留功能**：
- `GET /api/auth/code` - 获取验证码图片

**废弃功能**（由 FastAPI-Amis-Admin 替代）：
- `POST /api/auth/login` - 登录
- `POST /api/auth/logout` - 登出
- `GET /api/auth/info` - 获取用户信息
- `POST /api/auth/refresh` - 刷新Token
- `PUT /api/auth/password` - 修改密码

### 4.3 WebSocket 行情模块（ws_market_api.py）

**功能**：
- 实时行情推送（10Hz）
- 按需订阅机制
- 断线自动重连

**订阅管理**：
```python
_subscribers: Dict[str, Set[WebSocket]]  # symbol → websocket集合
_push_tasks: Dict[str, asyncio.Task]     # symbol → 推送任务
```


## 第五章：数据源层

### 5.1 模块总览（16个数据源适配器）

| 文件 | 说明 |
|------|------|
| `base_data_source.py` | 数据源抽象基类 |
| `data_source_factory.py` | 数据源工厂（懒加载+自动路由） |
| `data_source_health.py` | 健康检查与自动重连 |
| `simulated_adapter.py` | 模拟数据源（完全自包含） |
| `tqsdk_adapter.py` | TqSdk（国内期货） |
| `xtquant_adapter.py` | miniQMT（股票/基金/期权） |
| `ctp_adapter.py` | CTP（期货实时行情，支持多版本） |
| `myquant_adapter.py` | 掘金量化（token认证） |
| `joinquant_adapter.py` | JoinQuant（username+password） |
| `ricequant_adapter.py` | RiceQuant（license认证） |
| `tushare_adapter.py` | Tushare（token认证） |
| `akshare_adapter.py` | AKShare（无需认证） |
| `tickflow_adapter.py` | TickFlow（API Key） |
| `tiger_adapter.py` | 老虎证券 |
| `futu_adapter.py` | 富途证券 |
| `ib_adapter.py` | 盈透证券 |
| `oes_adapter.py` | 宽睿OES |

### 5.2 数据源工厂（data_source_factory.py）

**懒加载机制**：
- 启动时只注册模拟数据源
- 第三方适配器首次调用时动态加载
- 加载失败自动回退到模拟数据源

**调用流程**：
```
get_data_source(symbol)
    ↓
ConfigCenter.get_data_source(symbol)
    ↓
_ensure_adapter_loaded(source_name)
    ↓
_get_source(source_name)
    ↓
返回数据源实例
```

### 5.3 模拟数据源（simulated_adapter.py）

**核心功能**：
1. **历史K线合规加工**：提取统计特征 → 高斯Copula生成仿真数据 → 无法逆向还原
2. **实时行情仿真**：基于最后交易日数据，使用OU过程动态生成

**配置开关**：
```env
HISTORY_DATA_SIMULATION_ENABLED=true  # true=仿真模式（合规）
```


## 第六章：回测引擎

### 6.1 模块总览

| 文件 | 说明 |
|------|------|
| `vectorbt_runner.py` | VectorBT向量化回测（高速） |
| `event_driven_engine.py` | 事件驱动回测（逐K线精准模拟） |
| `portfolio_backtest.py` | 组合回测（多品种权重优化） |
| `slippage_model.py` | 动态滑点模型 |
| `backtest_compare.py` | 多策略回测对比 |
| `data_loader.py` | 回测数据加载器 |
| `bar_generator.py` | K线生成器（17种周期） |
| `event_bus.py` | 事件总线（发布-订阅） |
| `order_executor.py` | 模拟订单执行器 |
| `position_manager.py` | 模拟持仓管理器 |

### 6.2 VectorBT 回测流程

```
用户配置参数 → 加载历史数据 → 生成交易信号 → VectorBT执行回测 → 计算指标 → 返回结果
```

**核心指标**：
- 总收益率/年化收益率
- 夏普比率
- 最大回撤
- 胜率/盈亏比
- VaR/CVaR
- 索提诺比率/卡玛比率

### 6.3 事件驱动回测流程

```
逐K线循环:
    1. 更新持仓市价
    2. 发布 BAR 事件
    3. 策略处理 on_bar()
    4. 如果有信号，执行订单
    5. 更新持仓
    6. 发布 FILL 和 POSITION 事件
    7. 记录交易
```

### 6.4 组合回测

**权重策略**：
- 等权重（Equal）
- 信号强度加权（Signal Weight）
- 风险平价（Risk Parity）
- 最大夏普（Max Sharpe）


## 第七章：策略引擎

### 7.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_strategy.py` | 策略基类（所有策略必须继承） |
| `signals.py` | 信号检测器（RDP/双底/突破/缺口） |
| `signal_confirmer.py` | 信号确认器（含AI确认） |
| `risk_manager.py` | 风险管理器（仓位计算/追踪止损） |
| `daily_risk_manager.py` | 日内风控管理器 |
| `trade_engine.py` | 交易引擎（下单/持仓管理） |
| `auto_trader.py` | 自动开仓引擎（策略生命周期） |
| `strategy_manager.py` | 多策略管理器 |
| `strategy_params.py` | 策略参数管理器 |
| `plugin_loader.py` | 策略插件加载器（热加载） |
| `plugin_manager.py` | 策略插件管理器 |
| `strategy_ensemble.py` | 多策略组合运行器 |
| `hot_loader.py` | 热部署加载器 |

### 7.2 策略基类（base_strategy.py）

```python
class BaseStrategy(ABC):
    STRATEGY_ID: str = "base_strategy"
    STRATEGY_NAME: str = "基础策略"
    
    @abstractmethod
    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理 - 子类必须实现"""
        pass
```

### 7.3 20个内置策略

| 编号 | 策略名称 | 类型 |
|:----:|----------|------|
| S01 | TrendFollowStrategy | 趋势跟随 |
| S02 | TrendReversalStrategy | 趋势反转 |
| S03 | DoubleBottomStrategy | 双底交易 |
| S04 | BreakoutStrategy | 突破策略 |
| S05 | RDPTopStrategy | 顶部反转 |
| S06 | RDPBottomStrategy | 底部反转 |
| S07 | ExhaustionGapStrategy | 衰竭缺口 |
| S08 | FiftyPercentRetracementStrategy | 50%回调 |
| S09 | VolumeConfirmationStrategy | 成交量确认 |
| S10 | GannTimeCycleStrategy | 江恩时间周期 |
| S11 | GannAnglesStrategy | 江恩角度线 |
| S12 | SingleBottomStrategy | 单底买入 |
| S13 | TripleBottomStrategy | 三底买入 |
| S14 | PercentageRetracementStrategy | 百分比买卖 |
| S15 | ThreeWeekRuleStrategy | 三星期规则 |
| S16 | FiveSevenPointStrategy | 5/7点规则 |
| S17 | NewHighLowStrategy | 新高/新低追市 |
| S18 | SafestEntryStrategy | 最安全买卖点 |
| S19 | FastMarketStrategy | 快速市场价位 |
| S20 | ResonanceStrategy | 波动法则/共振 |

### 7.4 信号检测器（signals.py）

| 检测方法 | 说明 |
|----------|------|
| `detect_top_reversal_day()` | 顶部反转信号日 |
| `detect_bottom_reversal_day()` | 底部反转信号日 |
| `detect_double_bottom()` | 双底形态 |
| `detect_breakout()` | 突破老顶 |
| `detect_exhaustion_gap()` | 衰竭缺口 |

**信号优先级**：反转信号日 > 衰竭缺口 > 双底 > 突破

### 7.5 多策略组合（strategy_ensemble.py）

| 模式 | 说明 |
|------|------|
| `PARALLEL` | 所有策略独立运行，加权综合信号 |
| `VOTING` | 多数一致才执行 |
| `MASTER_SLAVE` | 主策略定方向，从策略定仓位 |
| `HIERARCHICAL` | 根据市场状态选择主导策略 |


## 第八章：交易执行层

### 8.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_executor.py` | 执行器抽象基类 |
| `executor_factory.py` | 执行器工厂（懒加载） |
| `order_monitor.py` | 订单监控器（超时撤单重发） |
| `batch_order_executor.py` | 批量订单执行器 |
| `tqsdk_executor.py` | TqSdk执行器（期货） |
| `ctp_executor.py` | CTP执行器（期货，支持多版本） |
| `xtquant_executor.py` | miniQMT执行器（股票） |
| `myquant_executor.py` | 掘金量化执行器（token） |
| `tiger_executor.py` | 老虎证券执行器 |
| `futu_executor.py` | 富途证券执行器 |
| `ib_executor.py` | 盈透证券执行器 |
| `oes_executor.py` | 宽睿OES执行器（股票） |

### 8.2 执行器工厂（executor_factory.py）

与数据源工厂采用相同的懒加载机制，按品种自动路由到对应的交易接口。

### 8.3 订单监控器（order_monitor.py）

**核心功能**：
1. 监控待成交订单（每5秒检查）
2. 超时自动撤单（默认30秒）
3. 自动重发（最多3次）


## 第九章：风控管理

### 9.1 风控规则类型（6种）

| 规则类型 | 说明 | 参数 |
|----------|------|------|
| `position_limit` | 仓位限制 | `max_position_ratio`, `max_single_position` |
| `max_order_value` | 单笔最大金额 | `max_value` |
| `daily_max_loss` | 每日最大亏损 | `max_loss`, `max_loss_ratio` |
| `trade_frequency_limit` | 交易频率限制 | `max_trades`, `time_window` |
| `blacklist` | 黑名单管理 | `blacklist_symbols` |
| `stop_loss_profit` | 止损止盈 | `stop_loss_ratio`, `take_profit_ratio` |

### 9.2 熔断机制

| 级别 | 说明 | 触发动作 |
|:----:|------|----------|
| 预警 | 阈值接近 | 仅通知 |
| 限制 | 阈值达到 | 禁止新开仓 |
| 暂停 | 阈值超过 | 禁止所有交易 |
| 紧急 | 严重超标 | 强制平仓 |

### 9.3 乐观锁并发控制

```sql
UPDATE risk_rules 
SET is_active = 1, version = version + 1
WHERE id = :id AND version = :version
```


## 第十章：AI模块

### 10.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_ai_model.py` | AI模型基类（统一接口） |
| `sklearn_model.py` | scikit-learn模型（默认） |
| `lstm_model.py` | PyTorch LSTM（可选） |
| `kronos_adapter.py` | Kronos金融大模型适配器 |

### 10.2 信号预测流程

```
K线数据 → 特征工程 → 模型预测 → 信号转换 → 策略确认
```

### 10.3 Kronos 适配器

**OHLC 后处理校验**：
```python
df['high'] = df[['open', 'high', 'low', 'close']].max(axis=1)
df['low'] = df[['open', 'high', 'low', 'close']].min(axis=1)
```


## 第十一章：因子层

### 11.1 模块总览

| 文件 | 说明 |
|------|------|
| `factor_registry.py` | 因子注册中心（单例） |
| `factor_engine.py` | 因子计算引擎（带LRU缓存） |
| `builtin_factors.py` | 33个内置因子 |

### 11.2 内置因子（33个）

**技术面因子（17个）**：
RSI, MACD, BOLL, ADX, ATR, CCI, KDJ, BIAS, DMI, TRIX, PSY, MOMENTUM, MFI, OBV, VOL_RATIO, BB_WIDTH, Aroon

**基本面因子（16个）**：
PE_TTM, PB, PS_TTM, PCF, PEG, ROE, ROA, GrossMargin, NetMargin, DebtRatio, RevenueGrowth, ProfitGrowth, MarketCap, FloatCap, FreeFloat, DividendYield

### 11.3 因子评估

| 指标 | 说明 |
|------|------|
| IC (Rank IC) | 因子值与未来收益的秩相关系数 |
| IC (Pearson) | 因子值与未来收益的皮尔逊相关系数 |
| 分组收益 | 按因子值分5组的平均收益 |
| 单调性 | 分组收益是否单调 |


## 第十二章：通知层

### 12.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_notifier.py` | 通知基类 |
| `notification_gateway.py` | 通知网关（统一入口） |
| `event_listener.py` | 事件监听器 |
| `wecom_notifier.py` | 企业微信机器人 |
| `dingtalk_notifier.py` | 钉钉机器人 |
| `email_notifier.py` | SMTP邮件 |
| `sms_notifier.py` | 短信（预留） |

### 12.2 通知流程

```
系统事件 → EventListener → NotificationGateway → 用户配置 → 并行发送
                                                    ↓
                                         站内/企微/钉钉/邮件/短信
```

### 12.3 支持的事件类型

| 事件 | 触发条件 |
|------|----------|
| `trade_filled` | 订单成交 |
| `trade_cancelled` | 订单撤销 |
| `risk_triggered` | 风控触发 |
| `strategy_started` | 策略启动 |
| `strategy_stopped` | 策略停止 |
| `system_alert` | 系统告警 |


## 第十三章：存储层

### 13.1 数据库表清单（16张表）

| 表名 | 说明 | 关键字段 |
|------|------|----------|
| `orders` | 订单表 | order_id, symbol, side, status, user_id |
| `trades` | 交易记录表 | symbol, price, pnl, strategy_id |
| `positions` | 持仓快照表 | symbol, qty, avg_price, unrealized_pnl |
| `daily_equity` | 每日权益表 | date, total_equity, cash |
| `funding_accounts` | 资金账户表 | name, broker, encrypted_password, user_id |
| `third_party_config` | 第三方配置表 | config_data(加密), auth_type |
| `strategy_instances` | 策略实例表 | name, strategy_code, parameters, user_id |
| `risk_rules` | 风控规则表 | rule_type, parameters, version |
| `backtest_tasks` | 回测任务表 | instance_id, status, result |
| `user_strategies` | 自定义策略表 | code(加密), status, version |
| `factor_definitions` | 因子定义表 | name, category, formula |
| `notifications` | 通知消息表 | user_id, type, title, content |
| `notification_configs` | 通知配置表 | enable_wecom, webhook, user_id |
| `audit_logs` | 审计日志表 | user_id, action, resource, ip_address |
| `strategy_params` | 策略参数表 | strategy_id, param_name, param_value |
| `optimization_runs` | 优化运行记录表 | run_id, best_params, best_value |

### 13.2 ORM 模型

所有表模型定义在 `src/core/storage/orm/models.py` 中，使用 SQLAlchemy 的 `declarative_base`。

### 13.3 数据仓库层（Repository Pattern）

提供各数据表的 CRUD 操作封装，使用 SQLAlchemy ORM，支持异步 Session。

| Repository | 对应表 | 核心方法 |
|------------|--------|----------|
| `OrderRepository` | orders | `save`, `get_by_id`, `update_status` |
| `TradeRepository` | trades | `save`, `get_by_symbol`, `get_by_date_range` |
| `PositionRepository` | positions | `save_snapshot`, `get_latest` |
| `DailyEquityRepository` | daily_equity | `save`, `get_by_days` |
| `FundingAccountRepository` | funding_accounts | `save`, `get_by_id`, `get_all` |
| `StrategyInstanceRepository` | strategy_instances | `save`, `get_by_user`, `update_status` |
| `RiskRuleRepository` | risk_rules | `save`, `get_by_user`, `update_status` |


## 第十四章：安全设计

### 14.1 加密体系

```
主密钥 (AITRADING_MASTER_KEY)
    ↓ PBKDF2 (100000次迭代, Salt)
AES-256-GCM 密钥
    ↓ 加密
第三方配置 / 账户密码 / 自定义策略代码
```

### 14.2 认证体系（新方案）

```
用户登录 → FastAPI-Amis-Admin 内置认证 → Session管理
    ↓
每个请求 → 认证中间件 → 用户身份 → 权限校验
    ↓
权限校验 → has_permission("resource:action")
```

### 14.3 多租户隔离

所有用户数据表包含 `user_id` 字段，API查询强制添加 `user_id = current_user.id` 条件。


## 第十五章：扩展机制

### 15.1 新增数据源

```python
# 1. 创建适配器类
class NewDataSource(BaseDataSource):
    def get_history(self, ...): ...
    def get_full_tick(self, ...): ...

# 2. 注册到工厂
_adapter_imports.append(('new_source', 'module.path', 'NewDataSource'))
```

### 15.2 新增策略插件

```python
# 1. 创建策略类（放在 src/strategies/）
class MyStrategy(BaseStrategy):
    STRATEGY_ID = "my_strategy"
    def on_bar(self, bar): ...

# 2. 系统自动加载（PluginLoader）
```

### 15.3 新增通知渠道

```python
# 1. 继承 BaseNotifier
class NewNotifier(BaseNotifier):
    async def send(self, ...): ...

# 2. 注册到网关
notification_gateway.register_notifier('new_channel', NewNotifier())
```


## 第十六章：目录与文件结构

### 16.1 完整工程目录

```
agiquant/
│
├── src/                              # 源码根目录
│   ├── api/                          # API 接口层（29个文件）
│   │   ├── __init__.py
│   │   ├── v1_api.py                 # API v1 路由聚合
│   │   ├── auth_api.py               # 用户认证 API（简化版）
│   │   ├── portfolio_api.py          # 投资组合 API
│   │   ├── strategy_api.py           # 策略管理 API
│   │   ├── strategy_instance_api.py  # 策略实例管理 API
│   │   ├── custom_strategy_api.py    # 自定义策略 API
│   │   ├── config_api.py             # 配置管理 API
│   │   ├── config_status_api.py      # 配置状态 API
│   │   ├── optimizer_api.py          # 参数优化 API
│   │   ├── attribution_api.py        # 归因分析 API
│   │   ├── report_api.py             # 报告生成 API
│   │   ├── backtest_api.py           # 回测 API
│   │   ├── backtest_engine_api.py    # 回测引擎 API
│   │   ├── symbol_api.py             # 品种管理 API
│   │   ├── fee_api.py                # 费用计算 API
│   │   ├── account_api.py            # 账户管理 API
│   │   ├── market_api.py             # 行情 API（17种K线周期）
│   │   ├── ws_market_api.py          # WebSocket 行情 API
│   │   ├── order_api.py              # 订单管理 API
│   │   ├── position_api.py           # 持仓管理 API
│   │   ├── risk_api.py               # 风险管理 API
│   │   ├── third_party_config_api.py # 第三方配置 API
│   │   ├── notification_api.py       # 消息通知 API
│   │   ├── export_api.py             # 策略导出 API
│   │   ├── factor_api.py             # 因子库管理 API
│   │   ├── audit_api.py              # 审计日志 API
│   │   ├── health_api.py             # 系统健康检查 API
│   │   └── dependencies.py           # FastAPI 依赖注入
│   │
│   ├── admin/                        # ★ FastAPI-Amis-Admin 管理后台（新增）
│   │   ├── __init__.py
│   │   ├── site.py                   # AdminSite 配置
│   │   ├── models/                   # ModelAdmin 注册
│   │   │   ├── __init__.py
│   │   │   ├── strategy.py           # 策略管理
│   │   │   ├── strategy_instance.py  # 策略实例管理
│   │   │   ├── order.py              # 订单管理
│   │   │   ├── backtest.py           # 回测管理
│   │   │   ├── portfolio.py          # 投资组合管理
│   │   │   ├── account.py            # 账户管理
│   │   │   ├── risk.py               # 风控管理
│   │   │   ├── config.py             # 配置管理
│   │   │   ├── notification.py       # 消息管理
│   │   │   ├── factor.py             # 因子管理
│   │   │   └── audit.py              # 审计日志
│   │   └── pages/                    # 自定义页面
│   │       ├── __init__.py
│   │       ├── dashboard.py          # 仪表盘
│   │       ├── kline.py              # K线图
│   │       ├── market.py             # 行情中心
│   │       └── studio.py             # 策略工坊
│   │
│   ├── config/                       # 配置层
│   │   ├── __init__.py
│   │   ├── settings.py               # 应用配置
│   │   ├── trading_hours.py          # 交易时段管理
│   │   ├── futures_config_manager.py # 期货配置管理器
│   │   ├── fee_calculator.py         # 费用计算器
│   │   └── config_center.py          # 配置中心
│   │
│   ├── core/                         # 核心业务逻辑
│   │   ├── __init__.py
│   │   │
│   │   ├── data/                     # 数据源层
│   │   │   ├── __init__.py
│   │   │   ├── base_data_source.py
│   │   │   ├── data_source_factory.py
│   │   │   ├── data_source_health.py
│   │   │   ├── simulated_adapter.py
│   │   │   ├── simulated_data/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── data_loader.py
│   │   │   │   ├── data_simulator.py
│   │   │   │   ├── data_generator.py
│   │   │   │   ├── data_writer.py
│   │   │   │   └── realtime_simulator.py
│   │   │   ├── tqsdk_adapter.py
│   │   │   ├── xtquant_adapter.py
│   │   │   ├── ctp_adapter.py
│   │   │   ├── myquant_adapter.py
│   │   │   ├── joinquant_adapter.py
│   │   │   ├── ricequant_adapter.py
│   │   │   ├── tushare_adapter.py
│   │   │   ├── akshare_adapter.py
│   │   │   ├── tickflow_adapter.py
│   │   │   ├── tiger_adapter.py
│   │   │   ├── futu_adapter.py
│   │   │   ├── ib_adapter.py
│   │   │   └── oes_adapter.py
│   │   │
│   │   ├── backtest/                 # 回测层
│   │   │   ├── __init__.py
│   │   │   ├── vectorbt_runner.py
│   │   │   ├── event_driven_engine.py
│   │   │   ├── portfolio_backtest.py
│   │   │   ├── slippage_model.py
│   │   │   ├── backtest_compare.py
│   │   │   ├── data_loader.py
│   │   │   ├── bar_generator.py
│   │   │   ├── event_bus.py
│   │   │   ├── order_executor.py
│   │   │   └── position_manager.py
│   │   ││   │   ├── strategy/                 # 策略引擎
│   │   │   ├── __init__.py
│   │   │   ├── base_strategy.py
│   │   │   ├── signals.py
│   │   │   ├── signal_confirmer.py
│   │   │   ├── risk_manager.py
│   │   │   ├── daily_risk_manager.py
│   │   │   ├── trade_engine.py
│   │   │   ├── auto_trader.py
│   │   │   ├── strategy_manager.py
│   │   │   ├── strategy_params.py
│   │   │   ├── strategy_ensemble.py
│   │   │   ├── plugin_loader.py
│   │   │   ├── plugin_manager.py
│   │   │   └── hot_loader.py
│   │   │
│   │   ├── execution/                # 交易执行层
│   │   │   ├── __init__.py
│   │   │   ├── base_executor.py
│   │   │   ├── executor_factory.py
│   │   │   ├── order_monitor.py
│   │   │   ├── batch_order_executor.py
│   │   │   ├── tqsdk_executor.py
│   │   │   ├── ctp_executor.py
│   │   │   ├── xtquant_executor.py
│   │   │   ├── myquant_executor.py
│   │   │   ├── tiger_executor.py
│   │   │   ├── futu_executor.py
│   │   │   ├── ib_executor.py
│   │   │   └── oes_executor.py
│   │   │
│   │   ├── analysis/                 # 分析层
│   │   │   ├── __init__.py
│   │   │   ├── portfolio_manager.py
│   │   │   ├── performance_attribution.py
│   │   │   ├── report_generator.py
│   │   │   ├── risk_metrics.py
│   │   │   ├── brinson_attribution.py
│   │   │   ├── monthly_heatmap.py
│   │   │   ├── symbol_scanner.py
│   │   │   ├── symbol_pool.py
│   │   │   └── factor_evaluator.py
│   │   │
│   │   ├── optimizer/                # 优化层
│   │   │   ├── __init__.py
│   │   │   ├── strategy_optimizer.py
│   │   │   └── portfolio_optimizer.py
│   │   │
│   │   ├── ai/                       # AI 层
│   │   │   ├── __init__.py
│   │   │   ├── base_ai_model.py
│   │   │   ├── sklearn_model.py
│   │   │   ├── lstm_model.py
│   │   │   └── kronos_adapter.py
│   │   │
│   │   ├── factors/                  # 因子层
│   │   │   ├── __init__.py
│   │   │   ├── factor_registry.py
│   │   │   ├── factor_engine.py
│   │   │   └── builtin_factors.py
│   │   │
│   │   ├── notification/             # 通知层
│   │   │   ├── __init__.py
│   │   │   ├── base_notifier.py
│   │   │   ├── notification_gateway.py
│   │   │   ├── event_listener.py
│   │   │   └── notifiers/
│   │   │       ├── wecom_notifier.py
│   │   │       ├── dingtalk_notifier.py
│   │   │       ├── email_notifier.py
│   │   │       └── sms_notifier.py
│   │   │
│   │   ├── sandbox/                  # 沙箱层
│   │   │   ├── __init__.py
│   │   │   └── docker_sandbox.py
│   │   │
│   │   ├── models/                   # 数据模型（Pydantic）
│   │   │   ├── __init__.py
│   │   │   ├── order.py
│   │   │   ├── position.py
│   │   │   ├── account.py
│   │   │   └── signal.py
│   │   │
│   │   ├── storage/                  # 存储层
│   │   │   ├── __init__.py
│   │   │   ├── database.py
│   │   │   └── orm/
│   │   │       ├── __init__.py
│   │   │       ├── models.py
│   │   │       └── repository.py
│   │   │
│   │   ├── account/                  # 账户管理
│   │   │   ├── __init__.py
│   │   │   └── account_manager.py
│   │   │
│   │   ├── security/                 # 安全模块
│   │   │   ├── __init__.py
│   │   │   └── encryption.py
│   │   │
│   │   └── utils/                    # 工具函数
│   │       ├── __init__.py
│   │       ├── logger.py
│   │       ├── symbol_manager.py
│   │       ├── symbol_registry.py
│   │       ├── helpers.py
│   │       ├── holiday_fetcher.py
│   │       └── constants.py
│   │
│   ├── strategies/                   # 策略实现（20个）
│   │   ├── __init__.py
│   │   ├── s01_trend_follow.py
│   │   ├── s02_trend_reversal.py
│   │   ├── s03_double_bottom.py
│   │   ├── s04_breakout.py
│   │   ├── s05_rdp_top.py
│   │   ├── s06_rdp_bottom.py
│   │   ├── s07_exhaustion_gap.py
│   │   ├── s08_fifty_percent_retracement.py
│   │   ├── s09_volume_confirm.py
│   │   ├── s10_gann_time_cycle.py
│   │   ├── s11_gann_angles.py
│   │   ├── s12_single_bottom.py
│   │   ├── s13_triple_bottom.py
│   │   ├── s14_percentage_retracement.py
│   │   ├── s15_three_week_rule.py
│   │   ├── s16_five_seven_point.py
│   │   ├── s17_new_high_low.py
│   │   ├── s18_safest_entry.py
│   │   ├── s19_fast_market.py
│   │   ├── s20_resonance.py
│   │   └── custom/                   # 用户自定义策略
│   │
│   ├── model/                        # Kronos AI模型
│   │   ├── __init__.py
│   │   ├── module.py
│   │   └── kronos.py
│   │
│   └── main.py                       # 应用入口
│
├── sh/                               # 脚本目录
│   ├── manage.sh                     # 统一服务管理脚本
│   ├── agiquant.sh                   # 后端服务管理脚本
│   ├── web.sh                        # 前端服务管理脚本（废弃）
│   ├── verify.sh                     # 功能验证脚本
│   ├── backup.sh                     # 数据备份脚本
│   ├── init_db.py                    # 数据库初始化
│   ├── import_config.py              # 配置导入
│   ├── init_third_party_configs.py   # 第三方配置初始化
│   └── add_license_header.py         # 批量添加许可证头
│
├── test/                             # 测试目录
│   ├── __init__.py
│   ├── conftest.py
│   ├── pytest.ini
│   ├── requirements-test.txt
│   ├── run_all_tests.py
│   ├── run_api_tests.py
│   ├── run_unit_tests.py
│   ├── run_integration_tests.py
│   ├── run_security_tests.py
│   ├── run_performance_tests.py
│   ├── run_cli_tests.py
│   ├── run_complete_tests.py
│   ├── run_data_source_tests.py
│   ├── run_executor_tests.py
│   ├── api/                         # API测试（20个）
│   ├── unit/                        # 单元测试（10个）
│   ├── integration/                 # 集成测试（8个）
│   ├── security/                    # 安全测试（6个）
│   ├── performance/                 # 性能测试（5个）
│   ├── cli/                         # CLI测试（10个）
│   └── fixtures/                    # 测试数据（9个）
│
├── docs/                             # 文档目录
│   ├── 01-核心文档/
│   ├── 02-开发测试/
│   ├── 03-部署运维/
│   └── 04-交接辅助/
│
├── db/                               # 数据库脚本目录
│   ├── schema.sql
│   └── alembic.ini
│
├── data/                             # 运行时数据目录
│   ├── base/                         # 映射文件
│   ├── code/                         # K线数据
│   ├── last/                         # 最后交易日数据
│   ├── equity/                       # 分红送股数据
│   └── holidays.json                 # 节假日数据
│
├── requirements.txt                  # Python 依赖清单
├── setup.py                          # 安装打包脚本
├── .env                              # 环境变量配置文件
├── .env.example                      # 环境变量配置模板
├── .gitignore                        # Git 忽略规则
├── README.md                         # 项目说明
└── LICENSE                           # AGPL-3.0 许可证
```

### 16.2 目录变更说明（V1.0 → V2.0）

| 目录/文件 | 变更类型 | 说明 |
|-----------|:--------:|------|
| `src/admin/` | 新增 | FastAPI-Amis-Admin 管理后台配置 |
| `src/web/` | 删除 | Vue 前端（不再使用） |
| `src/api/auth_api.py` | 简化 | 仅保留验证码生成 |
| `src/api/dependencies.py` | 简化 | 移除 USERS_DB，认证由 Admin 处理 |
| `src/main.py` | 修改 | 挂载 Admin 前端 |
| `sh/web.sh` | 废弃 | 不再需要独立前端服务 |
| `test/` | 保留 | 测试体系完整 |

### 16.3 文件统计

| 目录 | 文件数 | 说明 |
|------|:------:|------|
| src/api/ | 29 | API 路由 |
| src/admin/ | 15+ | ★ Admin 管理后台（新增） |
| src/config/ | 5 | 配置层 |
| src/core/ | 100+ | 核心业务逻辑 |
| src/strategies/ | 21 | 20个策略 + custom目录 |
| src/model/ | 3 | Kronos AI模型 |
| test/ | 80+ | 测试文件 |
| sh/ | 9 | 脚本文件 |
| docs/ | 40+ | 文档文件 |
| **总计** | **300+** | |


## 第十七章：性能优化

### 17.1 缓存策略

| 缓存类型 | 实现 | 说明 |
|----------|------|------|
| 因子计算 | LRU Cache | 避免重复计算 |
| 品种注册表 | 内存缓存 | 启动时加载 |
| 数据库查询 | SQLAlchemy 缓存 | 连接池 |

### 17.2 懒加载

- 第三方适配器：首次调用时动态导入
- 策略插件：首次调用时扫描目录
- 数据库连接：首次查询时建立

### 17.3 异步处理

- FastAPI 异步路由
- WebSocket 异步推送
- 通知异步发送


## 第十八章：总结

AgiQuant 后端系统具备以下核心能力：

| 能力 | 说明 |
|------|------|
| **数据层** | 16个数据源 + 17种K线周期 + 合规仿真 |
| **策略层** | 20个内置策略 + 自定义策略开发 + 多策略组合 |
| **回测层** | VectorBT + 事件驱动双引擎 + 组合回测 |
| **执行层** | 9个交易接口 + 订单幂等 + 超时监控 |
| **风控层** | 6种规则 + 4级熔断 + 乐观锁 |
| **因子层** | 33个内置因子 + IC/IR评估 |
| **通知层** | 7个渠道 + 事件驱动自动触发 |
| **管理层** | FastAPI-Amis-Admin 管理后台 + RBAC权限 |


**文档结束**
