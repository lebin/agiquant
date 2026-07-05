# AgiQuant（吉宽）量化交易管理平台  
## 系统设计与需求规格说明书 V3.3（完整版）

| 属性 | 内容 |
|------|------|
| 文档编号 | AGQ-SPEC-2026-V3 |
| 版本 | 4.0 |
| 状态 | 正式发布 |
| 日期 | 2026-07-05 |
| 变更说明 | V4.0: V9.5架构升级——新增TradePipeline/SignalRouter/TradingScheduler；22个V9.5风控模块；V9.5策略体系（做多7规则+做空4规则）；P1-P15全链路修复 |
| 目标受众 | 产品、前端、后端、策略引擎、测试、运维 |

---

## 1. 引言

### 1.1 编写目的
本文档旨在全面、详细地描述 **AgiQuant（吉宽）量化交易管理平台** 的功能需求、系统架构、数据设计、接口规范、AI 集成及非功能需求，作为开发团队迭代开发、测试与验收的唯一权威依据。

### 1.2 产品概述
**AgiQuant（吉宽）** 是一款面向中小私募基金与专业投资个人的一站式量化交易平台，深度融合 **人工智能（AI）**、**江恩理论（Gann）** 与 **量化交易（Quant）**，覆盖从行情数据、因子研究、策略开发、回测优化、交易执行到风控监控与报告分析的全生命周期。

**产品口号**：吉宽——让量化交易更宽广  
**品牌Slogan**：吉时入手，宽行天下

### 1.3 核心价值
- **信执分离**：策略算法（信号）与执行（资金/风控）解耦，通过“交易模板”实现策略产品化复用。
- **江恩原生**：内置完整的江恩理论工具（角度线、时间周期、轮中轮、反转信号日等），开箱即用。
- **AI 驱动**：内嵌 Kronos 时序预测引擎，集成 DeepSeek 等大模型实现智能解盘、市场扫描及策略生成。
- **极简部署**：默认 SQLite 零配置启动，支持渐进式升级至 PostgreSQL + DuckDB。

### 1.4 目标用户
| 角色 | 职责 |
|------|------|
| 基金经理 | 组合管理、交易计划配置、实盘监控、绩效评估 |
| 量化研究员 | 因子挖掘、策略开发、回测优化、参数寻优 |
| 交易员 | 信号审批、算法下单、持仓管理、条件单 |
| 风控专员 | 资金与策略监控、风险阈值处置、审计 |
| 系统管理员 | 用户权限、数据源配置、系统健康监控 |

---

## 2. 总体描述

### 2.1 产品范围
平台覆盖六大子系统：行情与数据、策略研究（因子+回测）、交易执行、风控监控、报告分析、系统管理。支持多市场（A股、期货、港股、美股、加密货币）的实时行情与历史数据，内置40+策略模板及完整的江恩理论工具集。

### 2.2 业务实体关系图
```
策略实例/策略组合 ──被引用──→ 交易模板 ──生成──→ 交易计划 ──绑定──→ 账户
交易计划 ──产生──→ 交易信号 ──审批后──→ 订单 ──成交──→ 持仓/成交明细
交易计划 (回测模式) ──生成──→ 回测分析记录
```

### 2.3 核心状态机
- **策略实例**：草稿 → 就绪 → 运行中（被计划引用） → 异常  
- **交易计划**：编辑中 → 回测运行中 → 回测完成 → 模拟运行中 → 实盘运行中 → 暂停/终止

---

## 3. 功能需求详细描述

### 3.1 功能菜单树
```
首页仪表盘
行情数据
├─ 行情中心
├─ K线图表
└─ AI分析
策略管理
├─ 策略模板
├─ 策略开发
├─ 策略实例
├─ 策略组合
├─ 回测分析
├─ 参数优化
└─ 因子研究
交易管理
├─ 交易模板
├─ 账户管理
├─ 交易计划
├─ 交易信号
├─ 订单与执行
├─ 持仓管理
└─ 成交明细
报告管理
├─ 账户绩效 / 账户报告
└─ 计划绩效 / 计划报告
配置管理
├─ 数据源管理
├─ 交易接口管理
├─ 因子库管理
└─ AI模型管理
监控中心
├─ 消息中心
├─ 策略监控
├─ 资金监控
├─ 接口监控
└─ 系统监控
系统管理
├─ 用户管理
├─ 角色权限
└─ 审计日志
```

### 3.2 首页仪表盘
- **可拖拽卡片布局**，默认卡片：资产总览、策略状态、今日信号、市场快照、AI洞察、告警消息。
- 实时推送（WebSocket），卡片可点击跳转详情。
- 快捷入口浮动按钮：创建策略实例、生成交易计划、查看报告。

### 3.3 行情数据模块
#### 3.3.1 行情中心
- 多市场实时行情表格，支持列排序/筛选/异动高亮（±5%变色）。
- 左侧树形市场分组，支持自选股同步。
- 多窗口独立模式。

#### 3.3.2 K线图表
- **图表**：集成 TradingView lightweight-charts，支持多周期、多指标、绘图工具（含江恩角度线、斐波那契）。
- **AI解盘**：手动触发，后端提取结构化数据（OHLCV、均线、MACD/RSI/KDJ数值、近期价格行为）组成文本Prompt，调用 DeepSeek 返回技术分析解读，前端展示。
- **本地形态识别**：TA-Lib 检测经典形态（头肩、双底等），将结果注入 Prompt。
- **风险提示**：所有AI结论标注“仅供参考”。

#### 3.3.3 AI市场扫描
- 定时扫描异动（量价异常），结合新闻标题生成卡片流（品种、触发时间、异动指标、AI一句话解读）。
- 可按等级/市场筛选，点击卡片跳转K线定位异动时点。

#### 3.3.4 AI预测
- 内嵌 Kronos 模型输出未来1/5/20日价格预测区间（80%置信区间）。
- DeepSeek 基于 Kronos 数值生成自然语言解读。
- 展示模型历史准确率，明确风险提示。

### 3.4 策略管理模块
#### 3.4.1 策略模板
- 分类：趋势跟踪、动量反转、网格/区间、多因子选股、套利对冲、CTA、择时、事件驱动、机器学习、**江恩理论**。
- 预置40+模板，卡片展示，可预览逻辑并一键创建策略实例。

**部分内置策略清单**：
- 趋势跟踪：双均线、海龟、MACD金叉死叉、SAR
- 动量反转：N日动量、布林带回归、RSI超买超卖
- 网格：网格交易、箱体突破
- 多因子：单/多因子打分、动态因子轮动
- 套利：配对交易、跨期/跨品种套利
- CTA：多品种趋势组合、波动率突破
- 择时：大盘择时、恐慌指数择时
- 机器学习：GBDT择时、LSTM预测
- **江恩理论12项**：见附录A

#### 3.4.2 策略开发
- **可视化编辑器**：拖拽因子、信号、风控节点，连线逻辑。
- **代码编辑器**：Monaco 编辑器，Python语言，因子库引用自动补全，Git版本管理。
- **快速回测**：编辑器内一键验证。
- **江恩专用节点**：横盘识别、老底老顶检测、反转信号日等。

#### 3.4.3 策略实例
- **创建向导**：
  1. 基本信息 + 绑定策略版本。
  2. **投资范围模式**（三选一）：
     - 单标的：单一品种。
     - 指定池：固定代码列表。
     - 动态筛选：选股逻辑（引用因子/表达式）、筛选范围、频率、最大持仓数。
- 实例仅生成信号，不含资金风控。
- 支持**快速回测**（默认100万资金，简单撮合）。

#### 3.4.4 策略组合
- 多策略实例信号融合：投票制、加权制、并行独立。
- 可进行快速回测查看理论绩效。
- 组合可作为信号源被交易模板引用。

#### 3.4.5 回测分析
- 统一展示所有回测记录（快速回测 / 计划回测）。
- **绩效指标表**：总收益率、年化收益、最大回撤、夏普比率、索提诺比率、卡尔玛比率、胜率、盈亏比、期望值、Alpha/Beta、总手续费等。
- **资金曲线**：基于每日权益数据（`equity_curve`）绘制的净值走势图，可叠加基准（买入持有）对比。
- **回撤曲线**：每日回撤百分比，支持标注最大回撤区间。
- **月度热力图**：按月统计收益率，以热力图展示，直观发现策略的季节性特征。
- **交易明细表**：逐笔展示交易方向（多/空）、入场/出场时间、入场/出场价格、盈亏金额、收益率、持仓时长，支持排序筛选导出。
- **持仓分析**：平均持仓时间、最大连续盈利/亏损次数、盈亏分布直方图。
- **保存为交易模板**：计划回测优秀时可一键提取配置生成模板。
- 回测结果数据同时持久化到 `backtest_tasks`（汇总）和 `backtest_trades`（逐笔明细）两张数据库表，支持历史回溯和级联删除。

#### 3.4.6 参数优化
- 选择策略实例，设定参数范围与优化目标。
- 算法：网格搜索、随机搜索、遗传算法、贝叶斯优化。
- 结果：热力图、最优组合、过拟合警告。
- 可一键更新策略实例参数。

#### 3.4.7 因子研究
- **因子看板**：多因子截面分布、时序均值。
- **单因子分析**：IC序列、IC均值/t值、分层回测（分5组，净值曲线）。
- **因子合成**：等权/IC加权/自定义权重，合成后绩效展示。
- **导出**：导入策略开发作信号变量。

### 3.5 交易管理模块
#### 3.5.1 交易模板
- **配置项**：选择信号源（策略实例/组合）；资金规则（比例/固定金额，单品种上限，持仓时限）；风控参数（止损止盈，连续亏损暂停，回撤阈值）；执行算法（限价/市价，TWAP/VWAP，滑点容忍度）。
- 支持“江恩风控模式”开关（应用G1模板默认参数）。
- 版本管理，已运行计划锁定版本。
- **生成交易计划**：选择模板，选择账户，选择模式（回测/模拟/实盘）。

#### 3.5.2 账户管理
- 列表：名称、类型（实盘/模拟）、经纪商、权益、可用。
- 添加：选择交易接口（CTP/miniQMT/富途等），填写凭证（加密存储），测试连接。

#### 3.5.3 交易计划
- 列表展示计划状态、关联模板/账户、盈亏。
- 详情：配置快照、资金占用、当日盈亏、信号列表。
- **模式切换**：回测 → 模拟 → 实盘，需二次确认与权限，绩效重置。
- **回测vs实盘对比**：自动叠加净值曲线。

#### 3.5.4 交易信号
- 信号队列：时间、计划、标的、方向、数量、价格类型、状态（待审/已批/已报/成交）。
- 操作：审批（批准/拒绝/修改）、批量审批，可设全自动执行。
- 审计记录所有审批操作。

#### 3.5.5 订单与执行 (OMS)
- 订单列表，生命周期可视化（泳道图）。
- 算法订单手动/自动创建，条件单设置（止损/止盈/OCO）。
- 订单状态：已提交 → 部分成交 → 全部成交/撤销/拒绝。

#### 3.5.6 持仓管理
- 实时持仓汇总表，多空、浮动盈亏、仓位占比。
- 单笔操作：平仓、调整止损止盈。
- 聚合视图：按计划/策略组合/账户维度。

#### 3.5.7 成交明细
- 历史成交查询，按时间/计划/标的筛选，导出CSV。

### 3.6 报告管理
- **账户绩效**：整体净值、回撤、夏普、风险分析（VaR、压力测试）、归因（Brinson/因子归因）。
- **计划绩效**：单计划绩效，回测与实盘对比。
- 报告可自定义模板，导出PDF/Excel，定时邮件发送。

### 3.7 配置管理
#### 3.7.1 数据源管理
- 支持行情源：Builtin（内置兜底）、TqSdk、XtQuant（miniQMT）、CTP、AKShare、MyQuant（掘金）、JoinQuant（聚宽）、RiceQuant（米筐）、Tushare、Futu（富途）、Tiger（老虎）、IB（盈透）、TickFlow、OES、Sina、Tencent、Sohu 等 17 个数据源。
- 配置：类型选择后动态加载字段，测试连接，设置品种优先级（拖拽排序）。
- 健康检查：延迟、时效性、错误率，自动降级/恢复，支持手动禁用/启用。
- 优先级管理：按市场配置数据源优先级，支持数据库持久化覆盖，前端拖拽调整。

#### 3.7.2 交易接口管理
- 支持：CTP（`openctp-ctp>=6.7.11`）、TqSdk、XtQuant（miniQMT）、MyQuant（掘金）、Futu（富途）、Tiger（老虎）、IB（盈透）、OES（宽睿）等 8 个交易接口。
- 配置凭证（加密存储到 `third_party_configs` 表），测试连接，主备接口设置。
- 账户模式区分：每个接口配置需指定为 `external_sim`（外部仿真）或 `real`（实盘），同一券商可创建多套配置（如 CTP 仿真 + CTP 实盘），通过 `config_name` 区分。
- 额外配置：通过 `extra_config` JSON 字段支持接口特有参数（如 CTP 的穿透式认证信息）。

#### 3.7.3 因子库管理
- 系统预置因子（技术指标、基本面、行情统计、WorldQuant Alpha、江恩因子）。
- 用户自定义因子：表达式编辑器，语法高亮，样例数据预览。
- 覆盖率监控，批量导入导出。

#### 3.7.4 AI模型管理
- **Kronos（内嵌预测模型）**：属于内部功能模块，类似K线预测方法，不需要心跳检查。模型按需加载推理。
- **外部模型配置**：DeepSeek等，填写API地址/Key，测试连接，设置Token限额。

### 3.8 监控中心
- **消息中心**：分类告警，通知方式配置（站内/邮件/短信/App推送）。
- **策略监控**：交易计划运行状态，各环节延迟，异常日志。
- **资金监控**：实时风险仪表盘，阈值报警，强制处置流程。
- **接口监控**：所有行情/交易接口连接状态矩阵，自动切换记录。
- **系统监控**：CPU/内存/磁盘/队列（管理员可见）。

### 3.9 系统管理
- **用户管理**：增删改查，关联角色，状态控制。
- **角色权限**：预置角色（管理员/基金经理/研究员/交易员/风控），细粒度到按钮级和数据范围（仅可见特定账户）。
- **审计日志**：记录所有关键操作（用户、IP、时间、模块、操作类型、结果），支持筛选导出。

---

## 4. 移动端设计

**实现方式**：第一版采用 **PWA（渐进式Web应用）**，Vue 响应式适配移动端，可添加到桌面，后续可演进为 React Native 原生应用。

**导航**：底部5个Tab：**首页、行情、交易、监控、我的**。

### 4.1 首页
- 资产概览、策略状态磁贴、待审批信号数、告警数、AI洞察卡片。

### 4.2 行情
- 自选列表实时刷新，横屏全屏K线，支持手势缩放与指标切换。
- AI解盘入口（与Web一致的数据驱动模式）。
- AI预测图表展示。

### 4.3 交易
- 账户总览与多账户切换。
- 交易计划列表，可暂停/启动。
- **信号审批**：推送通知，滑动审批/拒绝，详情含K线快照，操作需生物识别（指纹/面部）。
- **手动下单**：限价/市价，可选拆单算法，条件单设置。
- **持仓管理**：卡片式，平仓/改止损需生物识别。
- 成交查询。

### 4.4 监控
- 消息中心、策略状态卡片、资金风险度仪表、接口状态灯。

### 4.5 我的
- 个人设置、登录历史、操作日志（本人）、退出。

---

## 5. 系统架构与技术栈

### 5.1 技术栈（极简版）

| 层次 | 技术 | 说明 |
|------|------|------|
| Web前端 | Vue 3 + Vite + JavaScript | 轻量、响应式、单页应用 |
| 图表 | lightweight-charts + ECharts | K线图与统计图 |
| 状态管理 | Pinia | Vue 官方状态管理 |
| 移动端 | PWA + 响应式适配 | 可添加到桌面 |
| 后端框架 | FastAPI (Python 3.11+) | 异步、自动生成API文档 |
| ORM | SQLAlchemy | 统一数据库访问层 |
| 默认数据库 | SQLite (WAL模式) | 零配置，文件即数据库 |
| 可选分析库 | DuckDB | 嵌入式列存，极速历史K线/回测查询 |
| 可选生产库 | PostgreSQL 16 | 团队协作、高并发时切换 |
| 缓存 | 内存缓存 / Redis (可选) | 初期使用 Python lru_cache |
| 实时推送 | FastAPI WebSocket | 原生支持，无需额外中间件 |
| 消息队列 | Redis Streams (可选) | 初期可使用 FastAPI 后台任务 |
| AI推理 | Kronos 内嵌 (gRPC) + DeepSeek HTTP API | 预测与文本生成 |
| 部署 | Docker + Docker Compose (单容器) | 一键启动 |

### 5.2 数据库可插拔设计
- **配置驱动**：`config/database.yaml` 中指定 `default: sqlite` 或 `postgresql`。
- **SQLAlchemy 抽象**：所有模型定义不依赖特定数据库。
- **数据存储策略**：
  - 业务数据（用户、策略、交易）→ 主库（SQLite/PostgreSQL）。
  - 历史K线/Tick → 优先 DuckDB，若未启用则存主库。
- **迁移工具**：Alembic 自动化 schema 变更。

### 5.3 架构图（V9.5版）
```
Vue 3 Web / PWA
        ↓ HTTP/WebSocket
FastAPI 单体应用
├─ MarketDataGateway (行情网关，单例)
│   └─ DataSourceFactory → 17个数据源适配器（懒加载）
├─ TradingGateway (交易网关，单例)
│   └─ ExecutorFactory → 8个交易执行器（懒加载）
├─ TradingScheduler (★ V9.5 定时调度器)
│   └─ 盘前/盘中/盘后 三阶段任务调度
├─ 策略引擎
│   ├─ V9.5策略插件 (做多7规则+做空4规则+成交量+市场强弱)
│   ├─ SignalRouter (★ V9.5 信号路由，4种执行模式)
│   ├─ TradePipeline (★ V9.5 统一交易管道)
│   │   └─ 月度频率→熔断→跳空→闸门→N值仓位→Tick合规→下单
│   └─ VectorBTRunner → VectorBT 向量化回测
├─ V9.5风控引擎 (22个模块)
│   ├─ NValueEngine / GannPointCalculator / TickSizeManager
│   ├─ CircuitBreakerEngine (5级熔断状态机)
│   ├─ GapDetector / ReentryGate
│   └─ PyramidManager / ReversePositionManager
├─ 风控引擎 (内部模块)
└─ AI 服务网关 (内部模块)
        ↓
SQLAlchemy ORM
        ↓
┌──────────────────────────┐
│ SQLite (默认)            │
│ DuckDB (可选)            │
│ PostgreSQL (可选，生产)   │
└──────────────────────────┘
        ↓
外部行情源 / 交易柜台

CLI命令行工具 (python -m src.cli)
├─ 数据查询 (kline/quote)
├─ 策略回测 (backtest + 净值曲线图)
├─ 报表管理 (report summary/trades/performance)
├─ 配置管理 (config show/list/get/set/exchange)
├─ 交易管理 (trade plan/sim/signal/scheduler)
└─ 系统管理 (data/position/order/risk)
```

### 5.4 CLI命令行工具

AgiQuant提供完整的CLI命令行工具，支持无Web界面的独立操作：

| 命令类别 | 命令 | 功能说明 |
|---------|------|---------|
| 数据查询 | `kline` | K线历史数据查询 |
| | `quote` | 实时行情查询 |
| 策略回测 | `backtest` | V9.5策略回测（支持净值曲线图） |
| 报表管理 | `report summary` | 回测汇总统计（专业量化指标） |
| | `report trades` | 交易明细查询 |
| | `report performance` | 账户绩效报告 |
| 配置管理 | `config show` | 系统配置概览 |
| | `config exchange` | 交易所配置（88个品种） |
| 交易管理 | `trade plan` | 交易计划管理（创建/启动/暂停/停止） |
| | `trade sim` | 仿真交易管理（启动/状态/净值曲线图） |
| | `trade signal` | 交易信号审批（LIVE_MANUAL模式） |
| | `trade scheduler` | 调度器管理 |
| 系统管理 | `data` | 数据下载与更新 |
| | `position` | 持仓查询 |
| | `order` | 订单查询 |
| | `risk` | 风控状态查询 |

---

## 6. 数据设计

### 6.1 核心实体 ER 图（逻辑）

（此处用文字描述主要关系）

- `User` 1--* `Account`
- `User` 1--* `StrategyInstance`
- `StrategyInstance` *--* `StrategyCombo` (member)
- `StrategyInstance` 1--* `TradeTemplate` (被引用)
- `TradeTemplate` 1--* `TradePlan`
- `Account` 1--* `TradePlan`
- `TradePlan` 1--* `TradeSignal`
- `TradeSignal` 1--* `Order`
- `Order` 1--* `Position` / `Execution`

### 6.2 核心表结构示例（SQLAlchemy 模型）

```python
# 用户表
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password_hash = Column(String)
    role_id = Column(Integer, ForeignKey("roles.id"))
    is_active = Column(Boolean, default=True)

# 账户表
class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    type = Column(String)  # 'real', 'simulated'
    broker = Column(String)
    credentials = Column(LargeBinary)  # 加密存储
    equity = Column(Float, default=0.0)
    available = Column(Float, default=0.0)

# 策略实例
class StrategyInstance(Base):
    __tablename__ = "strategy_instances"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    version = Column(String)
    scope_mode = Column(String)  # 'single', 'pool', 'dynamic'
    scope_config = Column(JSON)
    status = Column(String, default='draft')

# 交易模板
class TradeTemplate(Base):
    __tablename__ = "trade_templates"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    signal_source_type = Column(String)  # 'instance', 'combo'
    signal_source_id = Column(Integer)
    capital_rule = Column(JSON)
    risk_rule = Column(JSON)
    execution_config = Column(JSON)
    version = Column(Integer, default=1)

# 交易计划
class TradePlan(Base):
    __tablename__ = "trade_plans"
    id = Column(Integer, primary_key=True)
    template_id = Column(Integer, ForeignKey("trade_templates.id"))
    account_id = Column(Integer, ForeignKey("accounts.id"))
    mode = Column(String)  # 'backtest', 'simulated', 'live'
    status = Column(String)
    start_time = Column(DateTime)
    performance = Column(JSON)  # 实时绩效统计
```

（其他表略，完整模型将在开发阶段定义）

---

## 7. 接口设计

### 7.1 REST API 规范
- 前缀：`/api/v1/`
- 认证：JWT Bearer Token
- 格式：JSON，分页统一使用 `page`/`page_size`。
- 错误响应：`{"error": {"code": "INVALID_PARAM", "message": "..."}}`

**部分端点示例**：
- `GET /api/v1/market/realtime?symbol=000001.SZ` → 实时行情
- `POST /api/v1/strategy/instances` → 创建策略实例
- `POST /api/v1/trade/templates/{id}/plans` → 从模板生成交易计划
- `GET /api/v1/trade/signals?plan_id=1` → 获取信号队列
- `POST /api/v1/trade/signals/{id}/approve` → 审批信号
- `GET /api/v1/backtest/records/{id}` → 回测详情

### 7.2 WebSocket 主题
- 行情：`ws://host/ws/market/{symbol}` → 订阅品种，推送标准化 MarketData（10Hz）
- 交易：`ws://host/ws/trade` → 信号推送、订单状态更新、持仓变动（自动订阅 trade.signal/order/position）
- 监控：`ws://host/ws/monitor` → 风控事件、熔断状态、策略状态、系统通知（自动订阅 risk.*/monitor.*/notification）

**实时事件中心（RealtimeHub）**：单例异步事件总线，支持通配符匹配（如 `risk.*` 匹配所有风控主题），集成到 NotificationEventListener 和 SignalRouter。

### 7.3 统一行情适配器接口（内部）
```python
# 抽象基类：所有数据源适配器必须实现
class BaseDataSource(ABC):
    @abstractmethod
    def get_history(symbol, frequency, start_time, end_time, fields) -> pd.DataFrame

    @abstractmethod
    def get_full_tick(symbols: List[str]) -> Dict[str, Quotation]

    @abstractmethod
    def check_health() -> bool

    @abstractmethod
    def reconnect()

    # 可选：实时行情订阅推送
    def subscribe(symbol, callback)
    def unsubscribe(symbol, callback)
```

### 7.4 统一交易适配器接口（内部）
```python
# 抽象基类：所有交易执行器必须实现
class BaseExecutor(ABC):
    @abstractmethod
    def order_stock(account, stock_code, order_type, order_volume, price) -> Dict
        # 返回: {"order_id", "status", "symbol", "volume", "price", "order_type"}

    @abstractmethod
    def cancel_order(order_id) -> bool

    @abstractmethod
    def get_positions() -> pd.DataFrame

    # 可选
    def get_account_info() -> Dict
    def reconnect()
    def check_health() -> bool

# 统一交易网关（单例）
class TradingGateway:
    def order(account, symbol, order_type, order_volume, price,
              order_direction, strategy_id) -> Dict
    def cancel_order(order_id) -> bool
    def get_positions() -> pd.DataFrame
    def get_account_info() -> Dict[str, Dict]
    def get_order(order_id) -> Dict
    def get_orders(symbol=None, status=None) -> List[Dict]
    def get_routing_status() -> Dict  # 所有接口连接状态
    def disable_executor(name) / enable_executor(name)
```

---

## 8. 行情与交易网关

### 8.1 行情网关架构设计

行情网关（`MarketDataGateway`）是整个行情数据模块的**核心入口**，采用单例模式实现，对外暴露统一接口，对内按品种智能路由到最合适的数据源。当主数据源故障时，自动切换备用源，支持多数据源聚合去重和互补回填。

#### 8.1.1 架构分层

```
┌──────────────────────────────────────────┐
│  对外 API (REST / WebSocket)              │
├──────────────────────────────────────────┤
│  MarketDataGateway（统一行情网关，单例）    │
│  ├─ 智能路由                              │
│  ├─ 故障切换                              │
│  ├─ 多源聚合去重                           │
│  └─ 健康监控                              │
├──────────────────────────────────────────┤
│  DataSourceFactory（数据源工厂，单例）      │
│  └─ 懒加载 14 个数据源适配器               │
├──────────────────────────────────────────┤
│  具体适配器 (BaseDataSource 子类)          │
│  ├─ TqSdk | XtQuant | CTP | AKShare      │
│  ├─ Futu | Tiger | IB | MyQuant          │
│  ├─ JoinQuant | RiceQuant | Tushare       │
│  ├─ TickFlow | OES | Builtin             │
│  └─ Sina | Tencent | Sohu (原生工具)       │
├──────────────────────────────────────────┤
│  外部行情源 / 交易柜台                     │
└──────────────────────────────────────────┘
```

#### 8.1.2 核心设计模式

**适配器模式**：所有数据源适配器继承自抽象基类 `BaseDataSource`，定义统一接口：

```python
class BaseDataSource(ABC):
    @abstractmethod
    def get_history(symbol, frequency, start_time, end_time, fields) -> pd.DataFrame
    @abstractmethod
    def get_full_tick(symbols) -> Dict
    @abstractmethod
    def check_health() -> bool
    @abstractmethod
    def reconnect()

    # 可选：实时订阅
    def subscribe(symbol, callback)
    def unsubscribe(symbol, callback)
```

**工厂模式**：`DataSourceFactory` 单例工厂负责懒加载所有数据源适配器，启动时不导入任何第三方 SDK，首次调用时通过 `__import__()` 动态加载，避免因缺少某个依赖导致系统无法启动。

**单例模式**：`MarketDataGateway` 和 `DataSourceFactory` 均为单例，全局唯一实例，确保路由状态一致性。

#### 8.1.3 数据模型

行情数据使用 `Kline` 和 `Quotation` 两个 dataclass 模型：

| 模型 | 用途 | 核心字段 |
|------|------|----------|
| `Kline` | K线基类 | open, high, low, close, volume, amount, avg_price, change, turnover_rate 等 30+ 字段，价格/量能均使用 Decimal 精度类型 |
| `Quotation` | 实时行情（继承 Kline） | 扩展最新成交价、盘口（买一/卖一价+量）、期货专用字段（前持仓/最大持仓）、股本市值、估值指标等 |

精度常量：价格 `PRICE_SCALE=6`、成交量 `VOLUME_SCALE=0`、比率 `RATE_SCALE=4`，确保金融计算的精确性。

#### 8.1.4 数据源完整矩阵

| 数据源 | 市场 | 实时 | 历史K线 | Tick | 依赖 | 类型 |
|--------|------|:----:|:----:|:----:|------|------|
| Builtin | 全部 | ✅ | ✅ | ❌ | 无（本地CSV+仿真） | 内置兜底 |
| TqSdk | 期货 | ✅ | ✅ | ✅ | tqsdk | 第三方 |
| XtQuant | 股票/基金/指数 | ✅ | ✅ | ✅ | xtquant | 第三方 |
| CTP | 期货 | ✅ | ❌ | ❌ | openctp-ctp | 第三方 |
| AKShare | 全市场 | ✅ | ✅ | ❌ | akshare | 第三方 |
| MyQuant | 全部 | ✅ | ✅ | ✅ | gm（掘金） | 第三方 |
| JoinQuant | 股票/期货 | ✅ | ✅ | ✅ | jqdatasdk | 第三方 |
| RiceQuant | 股票/期货 | ✅ | ✅ | ✅ | rqdatac | 第三方 |
| Tushare | 股票/期货 | ✅ | ✅ | ✅ | tushare | 第三方 |
| Futu | 港股/美股/A股 | ✅ | ✅ | ❌ | futu-api | 第三方 |
| Tiger | 港股/美股/A股 | ✅ | ✅ | ❌ | tigeropen | 第三方 |
| IB | 全球 | ✅ | ✅ | ❌ | ib_insync | 第三方 |
| TickFlow | 全部 | ✅ | ✅ | ❌ | tickflow | 第三方 |
| OES | 股票 | ✅ | ❌ | ❌ | 无（原生socket） | 第三方 |
| Sina | 期货 | ✅ | ❌ | ❌ | HTTP | 原生工具 |
| Tencent | A股 | ✅ | ❌ | ❌ | HTTP | 原生工具 |
| Sohu | 股指 | ✅ | ❌ | ❌ | HTTP | 原生工具 |

#### 8.1.5 智能路由与故障切换

**路由机制**：`MarketDataGateway` 为每个品种维护候选数据源优先级列表，按以下规则路由：

1. **按市场分组**：期货优先使用 TqSdk > CTP > Sina > AKShare；A股优先使用 XtQuant > Tencent > AKShare
2. **健康状态过滤**：自动跳过 `UNAVAILABLE`、`DISABLED` 状态的数据源
3. **故障降级**：主数据源调用失败时，自动尝试下一个候选源（`get_history` 支持多级降级回退）
4. **多源互补**：`get_history_multi_source()` 支持从多个数据源获取不同时间段的数据，合并去重缺失日期

**数据源状态机**：

| 状态 | 说明 | 行为 |
|------|------|------|
| `UNKNOWN` | 未知/初始状态 | 首次使用时需健康检查 |
| `HEALTHY` | 正常 | 可正常路由 |
| `DEGRADED` | 降级（高延迟） | 降低优先级，仍可使用 |
| `UNAVAILABLE` | 不可用 | 自动跳过，定时重试 |
| `DISABLED` | 手动禁用 | 完全不参与路由 |

**健康监控**：`DataSourceHealth` 独立监控器定期检查各数据源健康状态，异常时自动指数退避重连（最多 5 次），支持后台线程启停控制。可配置健康检查间隔和超时时间。

#### 8.1.6 内置兜底数据源（BuiltinDataSource）

为保证系统在无任何第三方依赖时仍可运行，内置了 `BuiltinDataSource` 作为终极兜底：

- **历史数据**：从本地 CSV 文件加载
- **实时行情**：无外部数据源时返回空行情标记，不生成模拟数据
- **零外部依赖**：`check_health()` 始终返回 `True`

---

### 8.2 交易网关架构设计

交易网关（`TradingGateway`）是整个交易执行层的**核心中枢**，采用单例模式，按品种和账户模式智能路由到最合适的交易接口，对外暴露统一的下单、撤单、查询接口。

#### 8.2.1 架构分层

```
┌──────────────────────────────────────────┐
│  对外 API (REST / WebSocket)              │
├──────────────────────────────────────────┤
│  TradingGateway（统一交易网关，单例）       │
│  ├─ 账户模式路由（内置仿真/外部仿真/实盘）   │
│  ├─ 下单降级机制                           │
│  ├─ 订单内存缓存                           │
│  └─ 接口健康监控                           │
├──────────────────────────────────────────┤
│  ExecutorFactory（执行器工厂，单例）        │
│  └─ 懒加载 8 个执行器，支持多配置共存       │
├──────────────────────────────────────────┤
│  具体执行器 (BaseExecutor 子类)            │
│  ├─ CTP | TqSdk | XtQuant | MyQuant      │
│  └─ Futu | IB | Tiger | OES              │
├──────────────────────────────────────────┤
│  OrderMonitor（订单超时监控）               │
│  BatchOrderExecutor（批量订单执行）         │
├──────────────────────────────────────────┤
│  外部交易柜台                             │
└──────────────────────────────────────────┘
```

#### 8.2.2 核心设计模式

**适配器模式**：所有交易执行器继承自抽象基类 `BaseExecutor`，定义统一接口：

```python
class BaseExecutor(ABC):
    @abstractmethod
    def order_stock(account, stock_code, order_type, order_volume, price) -> Dict
    @abstractmethod
    def cancel_order(order_id) -> bool
    @abstractmethod
    def get_positions() -> pd.DataFrame

    # 可选
    def get_account_info() -> Dict
    def reconnect()
    def check_health() -> bool
```

**工厂模式**：`ExecutorFactory` 单例工厂负责懒加载所有交易执行器，启动时不导入任何第三方 SDK，首次调用时动态加载。支持"同一类型多种配置"的实例创建（如多个不同券商的 CTP 配置）。

**单例模式**：`TradingGateway` 和 `ExecutorFactory` 均为单例。

#### 8.2.3 账户模式系统

系统定义三种账户模式，严格区分交易环境：

| 模式 | 值 | 说明 | 路由目标 |
|------|------|------|----------|
| 内置仿真 | `builtin_sim` | 完全本地模拟交易，不调用任何外部接口 | `TradingGateway._execute_builtin_sim()` |
| 外部仿真 | `external_sim` | 使用第三方提供的模拟环境（如 CTP SimNow） | 匹配 `account_mode='external_sim'` 的第三方配置 |
| 实盘 | `real` | 真实资金交易 | 匹配 `account_mode='real'` 的第三方配置 |

**内置仿真交易特点**：
- 默认初始资金 100,000 元（可从数据库覆盖）
- 订单立即以 `FILLED` 状态成交（模拟理想成交）
- 自动计算平均持仓成本（买入时加权平均）
- 卖出时自动回笼资金到可用余额
- 尝试从 `MarketDataGateway` 获取实时市价作为成交参考价
- 订单 ID 格式：`SIM_{timestamp}_{account_id前8位}`
- 下单前检查资金是否充足

#### 8.2.4 交易接口完整矩阵

| 接口 | 市场 | 下单 | 撤单 | 持仓 | 穿透式 | 依赖 | 认证方式 |
|------|------|:--:|:--:|:--:|:-----:|------|------|
| CTP | 期货（SHFE/DCE/CZCE/CFFEX/INE/GFEX） | ✅ | ✅ | ✅ | ✅ | openctp-ctp >= 6.7.11 | user_id+password+broker_id+穿透式(app_id+auth_code) |
| TqSdk | 期货 | ✅ | ✅ | ✅ | ❌ | tqsdk >= 3.10.1 | username+password（支持 TqSim 模拟盘和 TqAccount 实盘） |
| XtQuant | 股票/基金/期权 | ✅ | ✅ | ✅ | ❌ | xtquant >= 250516.1.1 | account_id+password |
| MyQuant | 股票/期货 | ✅ | ✅ | ✅ | ❌ | gm >= 3.0.184 | token |
| Futu | 港股/美股/A股 | ✅ | ✅ | ✅ | ❌ | futu-api >= 10.7.6708 | 连接本地富途牛牛客户端（host:port） |
| IB | 美股/港股/A股/期货 | ✅ | ✅ | ✅ | ❌ | ib_insync >= 0.9.86 | 连接本地 TWS/Gateway（host:port:clientId） |
| Tiger | 港股/美股/A股 | ✅ | ✅ | ✅ | ❌ | tigeropen >= 3.5.9 | tiger_id + RSA私钥 |
| OES | A股（SH/SZ） | ✅ | ✅ | ✅ | ❌ | 无（纯 socket+JSON） | user_id+password+account_id |

**市场-接口优先级映射**：

| 市场类型 | 优先级顺序（从高到低） |
|----------|------------------------|
| 期货（futures） | ctp > tqsdk > myquant > ib > builtin |
| 股票（stock） | xtquant > myquant > tiger > futu > ib > oes > builtin |
| 基金（fund） | xtquant > futu > builtin |
| 期权（option） | xtquant > builtin |
| 外汇（forex） | ib > builtin |
| 指数（index） | 不支持交易 |

> 优先级支持通过数据库 `gateway_priority_config` 表持久化覆盖，管理员可在配置页面拖拽调整。

#### 8.2.5 下单流程详解

```
TradingGateway.order(account, symbol, order_type, order_volume, price, order_direction, strategy_id)
    │
    ├─ [1] 回测上下文隔离检查
    │       ├─ account_id 以 "backtest_" 开头 → 直接 REJECTED
    │       └─ 调用栈中包含 backtest 文件 → 直接 REJECTED
    │
    ├─ [2] 品种分类（_classify_symbol）
    │       ├─ 指数（zs_ 前缀）→ 不支持交易，直接 REJECTED
    │       └─ 期货/股票分类
    │
    ├─ [3] 账户模式路由（_resolve_executor_for_account）
    │       ├─ account_mode='builtin_sim' → 内置仿真交易
    │       ├─ account_mode='external_sim' 或 'real'
    │       │   → 查询 trading_interface_configs 表
    │       │   → 匹配 executor_type + account_mode
    │       │   → 从 third_party_configs 表加载加密凭据
    │       └─ 无法解析 → 降级到 builtin_sim
    │
    ├─ [4a] 内置仿真路径
    │       → 检查资金充足性
    │       → 生成 SIM_xxx 订单ID
    │       → 状态直接设为 FILLED
    │       → 更新持仓和余额
    │
    └─ [4b] 第三方接口路径
            → ExecutorFactory 获取/创建执行器实例（支持多配置）
            → executor.order_stock(account, symbol, order_type, volume, price)
            → 下单成功 → 缓存订单到 _orders
            → 下单失败 → 自动查找同类型备用配置（_find_fallback_config）
                         ├─ 降级成功 → 返回结果
                         └─ 降级失败 → 返回 ERROR 状态
```

**关键安全规则**：
- 实盘失败**不会降级到内置仿真**（防止实盘订单误入仿真环境）
- 降级仅在**同类型第三方接口**之间进行
- 回测上下文通过双重检测（account_id 前缀 + 调用栈）严格隔离

#### 8.2.6 订单监控与风控

**订单超时监控（OrderMonitor）**：
- 后台线程每 5 秒检查待成交订单
- 超时（默认 30 秒）自动撤单
- 撤单后自动重新下单，最多重试 3 次
- 超过最大重试 → 记录错误日志，放弃重试

**下单前风控检查**：
- 资金充足性检查（内置仿真）
- 回测上下文隔离（防止回测误入真实交易）
- 指数不可交易检查
- 接口认证失败状态不自动重试（避免反复认证失败）

**接口健康监控**：
- 后台线程每 30 秒对所有已注册接口执行健康检查
- 状态：`UNKNOWN → CONNECTED / DISCONNECTED / AUTH_FAILED / ERROR`
- 支持手动 `disable_executor(name)` / `enable_executor(name)` 控制

**配置管理**：
- 每个证券公司的交易柜台配置通过 `trading_interface_configs` 表管理
- 支持同一券商配置多套参数（如 CTP 仿真 + CTP 实盘），通过 `config_name` 区分
- 凭证加密存储在 `third_party_configs` 表中
- 支持主备接口设置，故障时自动切换

---

### 8.3 回测引擎

回测引擎是策略验证的核心组件，基于 VectorBT 库实现高性能向量化回测，支持从策略信号到绩效评估、交易明细记录的完整链路。

#### 8.3.1 回测架构

```
┌──────────────────────────────────────────┐
│  REST API: /api/v1/backtest/tasks        │
├──────────────────────────────────────────┤
│  BacktestDataLoader（数据加载器）          │
│  ├─ 从数据源获取历史 K 线                  │
│  └─ 数据为空时回退到随机游走仿真            │
├──────────────────────────────────────────┤
│  策略信号生成                              │
│  ├─ 策略函数: df, params → signals Dict   │
│  └─ 支持 buy/sell/short/cover 四种信号     │
├──────────────────────────────────────────┤
│  VectorBTRunner（核心回测引擎）             │
│  ├─ VectorBT Portfolio.from_signals()     │
│  ├─ 绩效指标计算                           │
│  ├─ 交易明细提取                           │
│  └─ 权益曲线与收益曲线提取                  │
├──────────────────────────────────────────┤
│  结果持久化                                │
│  ├─ backtest_tasks 表（汇总结果 JSON）      │
│  └─ backtest_trades 表（逐笔交易明细）       │
└──────────────────────────────────────────┘
```

#### 8.3.2 VectorBTRunner 核心流程

`VectorBTRunner.run_backtest(df, symbol, strategy_func, params)` 执行以下步骤：

1. **空数据检查**：如果传入 DataFrame 为空，返回空字典并记录警告
2. **信号生成**：调用 `strategy_func(df, params)` 生成买卖信号，返回包含 `buy`/`sell`/`short`/`cover` 键的字典
3. **手续费计算**：通过 `FeeCalculator` 从期货配置管理器获取品种特定的手续费配置（支持按比例收费和固定收费）
4. **频率推断**：使用 `pd.infer_freq()` 推断数据频率，映射为标准格式（如 `B`→`1d`、`H`→`1h`）
5. **方向判断**：自动检测是否存在做空信号（`short`/`cover`），决定使用 `direction='both'` 或 `direction='longonly'`
6. **VectorBT 回测**：调用 `vbt.Portfolio.from_signals()` 构建投资组合，传入 OHLCV 数据、买卖信号、手续费率（`fees`）、滑点比例（`slippage=0.001`）、初始资金（默认 100,000）等参数
7. **结果提取**：从 Portfolio 对象提取绩效指标、交易明细、权益曲线和收益曲线

#### 8.3.3 绩效指标体系

回测完成后计算并返回以下绩效指标：

| 类别 | 指标 | 说明 |
|------|------|------|
| 收益类 | `total_return` | 总收益率 |
| | `total_return_pct` | 总收益率（百分比） |
| 风险类 | `max_drawdown` | 最大回撤 |
| | `max_drawdown_pct` | 最大回撤（百分比） |
| | `sharpe_ratio` | 夏普比率（年化） |
| | `sortino_ratio` | 索提诺比率 |
| | `calmar_ratio` | 卡尔玛比率（年化收益/最大回撤） |
| 交易类 | `total_trades` | 总交易次数 |
| | `win_rate` | 胜率 |
| | `avg_win` | 平均盈利 |
| | `avg_loss` | 平均亏损 |
| | `profit_factor` | 盈亏比 |
| | `expectancy` | 期望值 |
| 基准类 | `benchmark_return` | 买入持有收益率 |
| | `alpha` | Alpha（超额收益） |
| | `beta` | Beta（市场敏感度） |
| 资金类 | `start_value` / `end_value` | 起止资金 |
| | `total_commission` | 总手续费 |

#### 8.3.4 交易明细记录

系统自动从 `pf.trades.records_readable` 提取每笔交易的详细信息：

| 字段 | 说明 |
|------|------|
| `trade_id` | 交易编号 |
| `symbol` | 品种代码 |
| `size` | 交易数量 |
| `entry_date` / `exit_date` | 入场/出场时间 |
| `entry_price` / `exit_price` | 入场/出场价格 |
| `pnl` | 交易盈亏（绝对金额） |
| `return_pct` | 交易收益率（百分比） |
| `direction` | 交易方向（long/short） |
| `status` | 交易状态（Closed/Open） |
| `duration` | 持仓时长 |

交易明细同时保存到：
- 回测结果 JSON 的 `trades` 字段（API 直接返回）
- `backtest_trades` 数据库表（持久化存储，支持查询和级联删除）

#### 8.3.5 权益曲线与收益曲线

回测引擎还提取以下时序数据：

- **`equity_curve`**：每日权益曲线（从 `pf.value()` 获取），用于绘制资金曲线图
- **`returns`**：每日收益率序列（从 `pf.returns()` 获取），用于计算滚动指标和风险分析
- **`drawdown`**：回撤曲线，用于绘制回撤图和月度热力图

#### 8.3.6 回测数据库设计

**`backtest_tasks` 表**（任务级汇总）：

| 字段 | 类型 | 说明 |
|------|------|------|
| `task_id` | VARCHAR | 任务唯一标识（格式：`BT_{timestamp}_{6位随机hex}`） |
| `instance_id` | INTEGER | 关联的策略实例 ID |
| `user_id` | INTEGER | 所属用户（多租户隔离） |
| `symbol` | VARCHAR | 回测品种 |
| `start_date` / `end_date` | DATE | 回测起止日期 |
| `initial_capital` | DECIMAL | 初始资金 |
| `commission_rate` | DECIMAL | 手续费率 |
| `slippage` | DECIMAL | 滑点设置 |
| `status` | VARCHAR | 任务状态（running/completed/failed） |
| `result` | JSON | 完整回测结果（指标+曲线+交易明细） |
| `created_at` / `updated_at` | DATETIME | 时间戳 |

**`backtest_trades` 表**（逐笔交易明细）：

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER | 自增主键 |
| `trade_id` | INTEGER | 交易编号（来自 VectorBT） |
| `task_id` | VARCHAR | 关联的回测任务 ID |
| `symbol` | VARCHAR | 品种代码 |
| `user_id` | INTEGER | 所属用户 |
| `entry_date` / `exit_date` | DATETIME | 入场/出场时间 |
| `entry_price` / `exit_price` | DECIMAL | 入场/出场价格 |
| `size` | DECIMAL | 交易数量 |
| `pnl` | DECIMAL | 交易盈亏 |
| `return_pct` | DECIMAL | 收益率（百分比） |
| `direction` | VARCHAR | 方向（long/short） |
| `status` | VARCHAR | 状态（Closed/Open） |
| `duration` | VARCHAR | 持仓时长 |
| `created_at` | DATETIME | 记录创建时间 |

#### 8.3.7 回测 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/backtest/tasks` | 创建回测任务（传入 instance_id、日期范围、初始资金等） |
| GET | `/api/v1/backtest/tasks` | 回测任务列表（按用户过滤） |
| GET | `/api/v1/backtest/tasks/{task_id}` | 回测详情（含完整结果 JSON + 交易明细） |
| DELETE | `/api/v1/backtest/tasks/{task_id}` | 删除回测任务（级联删除交易明细） |
| GET | `/api/v1/backtest/tasks/{task_id}/report` | 生成回测报告 HTML（含绩效指标表、资金曲线、交易明细表格） |

**创建回测任务请求示例**：

```json
{
  "instance_id": 1,
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "initial_capital": 1000000,
  "commission_rate": 0.0003,
  "slippage": 0.001
}
```

**回测结果响应包含**：
- `task_id`：任务 ID
- `status`：运行状态
- `result.metrics`：绩效指标
- `result.trades`：逐笔交易明细（方向、入场/出场时间价格、盈亏、收益率、持仓时长）
- `result.equity_curve`：每日权益曲线数据
- `result.returns`：每日收益率序列
- `result.drawdown`：回撤曲线数据

#### 8.3.8 回测数据流与安全隔离

**数据加载策略**：
- 优先从配置的数据源获取真实历史 K 线
- 数据为空时自动回退到随机游走仿真数据（确保回测总能运行）
- 支持从策略实例的 `parameters` JSON 中读取策略参数

**回测与实盘隔离**：
- 回测使用独立的 `VectorBTRunner`，不经过 `TradingGateway`
- `TradingGateway` 通过双重检测（`account_id` 前缀 + 调用栈）拒绝回测请求
- 回测账户使用 `backtest_` 前缀的虚拟账户 ID
- 回测结果存储到独立的 `backtest_tasks` 和 `backtest_trades` 表

**交易模板与回测的衔接**：
- 策略实例快速回测：在策略管理页面一键验证策略效果
- 交易计划回测：从交易模板生成交易计划时，选择"回测模式"运行
- 回测结果可一键保存为交易模板（提取信号源、资金规则、风控参数等配置）

---

## 9. AI 集成详细方案

### 9.1 模型分工
- **Kronos（内嵌）**：纯数值时序预测，输入 OHLCV，输出价格区间与方向概率。
- **DeepSeek 等外部模型**：自然语言理解与生成，处理解盘、市场扫描、策略生成、报告解读。

### 9.2 K线解盘实现
1. 用户点击“AI解盘”，后端提取当前K线结构数据（均线、指标数值、近期涨跌连续天数等）组成文本Prompt。
2. 本地 TA-Lib 检测形态，将结果（如“双底”）加入 Prompt。
3. 调用 DeepSeek API，返回技术分析文本。
4. 前端展示，附风险提示。

### 9.3 AI预测实现
1. 后端获取历史K线 → Kronos 预测 → 得到未来N期价格分布。
2. 将分布数值传给 DeepSeek，生成“未来5日有68%概率上涨至XX元”的解读。

### 9.4 AI模型管理
- 配置中心提供外部模型配置（Base URL、API Key、模型名称），支持测试连接。
- 每日 Token 使用量监控与限额。

---

## 10. 策略模板与因子库

### 10.1 内置策略模板（40+）
已在3.4.1节列出，其中江恩理论12项详见附录A。

### 10.2 因子库
- **系统预置**：技术指标（TA-Lib）、基本面（PE、PB等）、行情统计（收益率、波动率等）、WorldQuant Alpha精选、江恩因子。
- **表达式语言**：支持 `rank`, `delay`, `delta`, `ts_sum`, `ts_corr`, `cross` 等函数，类似主流平台。
- **自定义因子**：可视化编辑器，预览数据，覆盖率监控。

---

## 11. 品牌设计

### 11.1 品牌名称
- **英文**：AgiQuant（/ˈædʒi kwɑːnt/）
- **中文**：吉宽（Jí Kuān）
- **释义**：Agi = AI + Gann + intelligence；Quant = Quantitative；隐含 AGI + Quant 的愿景。

### 11.2 品牌口号
- 品牌口号：吉宽——让量化交易更宽广
- Slogan：吉时入手，宽行天下

### 11.3 VI 设计（摘要）
- **Logo**：字母 “A” 与江恩角度线融合，蓝紫渐变科技感。
- **主色**：科技蓝 `#1E6FFF`，深蓝背景 `#0A1F44`，金色（江恩）`#D4A843`。
- **字体**：Inter（Web）、系统默认（App）、JetBrains Mono（代码）。
- **吉祥物**：“吉吉”狐狸（可选）。

### 11.4 产品内应用
- 登录页、导航栏、加载动画、报表页眉/页脚、App 启动屏均统一品牌视觉。

---

## 12. 非功能需求

### 12.1 性能
- 行情推送延迟 < 100ms（内网）。
- 信号生成延迟 < 500ms。
- 日线回测（10年50标的）< 5 秒（基于 VectorBT 向量化计算）。
- 并发用户 ≥ 200，行情订阅 ≥ 500。

### 12.2 安全
- 全站 HTTPS / WSS。
- 交易凭证 AES-256 加密存储。
- App 端关键操作（审批、下单）须生物识别。
- 审计日志保留不少于1年。

### 12.3 可用性
- 核心服务可用性 ≥ 99.5%（非单机 SQLite 模式下）。
- 行情/交易网关主备自动切换，WebSocket 断线重连。

### 12.4 兼容性
- 浏览器：Chrome/Firefox/Edge 最近两个版本。
- 移动端：iOS 15+ Safari，Android 12+ Chrome。

---

## 13. 部署与运维

- **极简部署**：`docker run -p 8000:8000 -v ./data:/app/data agiquant`（单容器含 SQLite，数据持久化）。
- **标准部署**：应用容器 + PostgreSQL 容器 + Redis 容器（可选），docker-compose 编排。
- **日志监控**：Prometheus + Grafana（指标），ELK（应用日志），后期引入。
- **CI/CD**：GitLab CI 或 GitHub Actions。

---

## 14. 验收标准与测试场景

### 14.1 测试策略总述

AgiQuant 采用**三层测试金字塔**策略，从底层到顶层逐级覆盖，确保系统质量：

```
         ┌─────────┐
         │ E2E测试  │  ← Playwright 浏览器自动化，覆盖关键用户流程
        ┌┴─────────┴┐
        │ API集成测试│  ← 接口契约验证、数据一致性、权限控制
       ┌┴───────────┴┐
       │  单元测试    │  ← 核心模块独立验证，覆盖率达80%+
       └─────────────┘
```

### 14.2 单元测试覆盖范围

单元测试覆盖以下核心模块，每个模块独立验证，mock外部依赖：

| 测试模块 | 覆盖内容 | 测试框架 | 覆盖率目标 |
|----------|----------|----------|-----------|
| 行情数据 | 数据源适配器（Builtin/Sina/Tencent等）、数据解析与标准化、K线聚合、Tick处理、数据校验 | pytest + unittest.mock | ≥ 85% |
| 策略引擎 | 策略模板逻辑（40+模板）、信号生成（buy/sell/short/cover）、投资范围模式解析（单标的/指定池/动态筛选）、策略组合融合规则（投票/加权/并行） | pytest | ≥ 85% |
| 回测引擎 | VectorBTRunner核心流程、信号到交易转换、绩效指标计算（夏普/回撤/胜率等）、交易明细提取、权益曲线生成、手续费计算（FeeCalculator） | pytest + pandas | ≥ 90% |
| 交易执行 | TradingGateway路由逻辑、账户模式切换（内置仿真/外部仿真/实盘）、下单流程、订单状态机、持仓计算、撤单逻辑、回测隔离检查 | pytest + unittest.mock | ≥ 85% |
| 风控管理 | 止损止盈触发、连续亏损暂停、回撤阈值监控、资金充足性检查、江恩风控模式参数应用 | pytest | ≥ 80% |
| 数据存储 | SQLAlchemy模型CRUD、数据迁移（Alembic）、加密存储（AES-256）、JSON字段序列化/反序列化、多租户数据隔离 | pytest + SQLite内存库 | ≥ 80% |
| API接口 | 请求参数校验、JWT认证/授权、分页逻辑、错误码映射、WebSocket连接管理、CORS配置 | pytest + httpx | ≥ 85% |

### 14.3 API集成测试策略

API集成测试验证后端服务各模块间的协作和数据流完整性：

- **接口契约验证**：所有 REST API 端点（认证类 `/api/auth/*`，业务类 `/api/v1/*`，管理后台 `/api/v1/admin/*`）按附录D定义验证请求/响应格式
- **数据一致性**：跨表操作的事务完整性（如创建交易计划同时更新策略实例状态）
- **权限控制**：基于角色的接口访问控制（管理员/基金经理/研究员/交易员/风控），验证未授权拒绝
- **并发安全**：并发下单、并发信号审批的数据正确性
- **WebSocket集成**：行情推送、交易状态推送、监控数据推送的连接生命周期和消息格式
- **外部依赖Mock**：第三方数据源和交易接口使用Mock Server模拟

### 14.4 E2E自动化测试策略（Playwright）

基于 Playwright 的浏览器自动化测试，覆盖关键用户流程：

| 测试工具 | Playwright (Chromium/Firefox/WebKit) |
|----------|--------------------------------------|
| 测试环境 | 前端 Vite dev server + 后端 FastAPI test server |
| 数据隔离 | 每个测试用例使用独立测试数据库（SQLite内存库），测试前后自动重置 |
| 执行策略 | CI/CD 流水线自动触发 + 本地开发手动执行 |

**E2E测试场景覆盖**：

| 编号 | 场景名称 | 覆盖模块 | 优先级 |
|------|----------|----------|--------|
| E2E-01 | 用户登录→仪表盘→登出完整流程 | 登录/仪表盘 | P0 |
| E2E-02 | 行情中心→市场树切换→K线图表→AI解盘 | 行情数据 | P0 |
| E2E-03 | 策略模板浏览→创建实例→快速回测→查看回测详情 | 策略管理 | P0 |
| E2E-04 | 创建交易模板→添加账户→生成交易计划→启动计划→信号审批 | 交易管理 | P0 |
| E2E-05 | 数据源添加→配置→测试连接→优先级调整 | 配置管理 | P1 |
| E2E-06 | 交易接口添加→配置→账户绑定 | 配置管理 | P1 |
| E2E-07 | 监控中心→消息查看→策略状态→接口状态 | 监控中心 | P1 |
| E2E-08 | 用户管理→角色权限配置→审计日志查询 | 系统管理 | P1 |
| E2E-09 | 报告管理→账户绩效查看→报告导出 | 报告管理 | P2 |
| E2E-10 | 策略组合创建→回测→保存为交易模板 | 策略管理 | P2 |

### 14.5 测试分层与责任矩阵

| 测试层次 | 执行频率 | 执行环境 | 责任人 | 通过标准 |
|----------|----------|----------|--------|----------|
| 单元测试 | 每次commit | 本地 + CI | 开发工程师 | 全部通过，覆盖率≥80% |
| API集成测试 | 每次PR | CI | 后端开发 + 测试工程师 | 全部通过 |
| E2E测试 | 每日构建 + 发布前 | CI (staging) | 测试工程师 | 关键路径100%通过 |
| 人工验收 | 每个迭代/Sprint | Staging环境 | 产品经理 + QA | 按验收清单逐项确认 |

### 14.6 测试环境配置要求

| 配置项 | 单元测试 | 集成测试 | E2E测试 |
|--------|----------|----------|---------|
| 数据库 | SQLite内存库 | SQLite文件库 | SQLite文件库 |
| 缓存 | Mock/无 | 内存缓存 | 内存缓存 |
| 行情数据 | Mock适配器 | 内置Builtin数据源 | 内置Builtin数据源 |
| 交易接口 | Mock执行器 | 内置仿真模式 | 内置仿真模式 |
| AI服务 | Mock | Mock | Mock |
| 浏览器 | 不需要 | 不需要 | Chromium/Firefox/WebKit |
| 并发 | 单线程 | 单线程 | 单浏览器实例 |

**CI/CD集成**：
```yaml
# 测试流水线示例（GitHub Actions / GitLab CI）
test-pipeline:
  stages:
    - unit-test      # pytest --cov=src --cov-report=xml
    - integration    # pytest test/integration/
    - e2e            # npx playwright test --project=chromium
  artifacts:
    - coverage.xml
    - playwright-report/
```

### 14.7 功能验收
- 策略研发全流程（因子→回测→模板→计划→模拟→实盘）状态正确，数据一致。
- 信号审批：策略产生信号 → App推送 → 审批 → 订单 → 成交 → 持仓更新。
- 风控处置：回撤超限 → 告警 → 自动暂停计划 → 消息推送成功。
- 江恩策略：至少3个江恩模板可正确产生信号并回测。
- AI功能：解盘、市场扫描、预测返回合理结果并含风险提示。
- 多账户复用：同一模板可在不同账户生成独立交易计划，绩效隔离。

### 14.8 非功能验收
- 压力测试：200并发用户持续10分钟，行情延迟<100ms。
- 安全测试：凭证加密存储验证，无明文传输。
- 容灾测试：主行情源断连自动切换备源，业务无中断。

---

## 附录A：江恩理论策略模板详细设计

---

## 附录B：枚举值定义

### B.1 策略实例状态
| 值 | 说明 |
|----|------|
| `draft` | 草稿，尚未就绪 |
| `ready` | 就绪，可被交易计划引用 |
| `running` | 运行中（至少被一个活跃交易计划引用） |
| `error` | 异常，需人工检查 |

### B.2 策略实例投资范围模式
| 值 | 说明 |
|----|------|
| `single` | 单标的交易 |
| `pool` | 指定标的池 |
| `dynamic` | 动态筛选 |

### B.3 策略组合融合规则
| 值 | 说明 |
|----|------|
| `vote` | 投票制（过半数通过） |
| `weighted` | 加权制（按权重加总，与阈值比较） |
| `parallel` | 并行独立（仅汇总，不融合） |

### B.4 交易计划运行模式
| 值 | 说明 |
|----|------|
| `backtest` | 回测模式 |
| `simulated` | 模拟交易模式 |
| `live` | 实盘交易模式 |

### B.5 交易计划状态
| 值 | 说明 |
|----|------|
| `editing` | 编辑中 |
| `backtesting` | 回测运行中 |
| `backtest_done` | 回测完成 |
| `simulating` | 模拟运行中 |
| `live` | 实盘运行中 |
| `paused` | 已暂停 |
| `terminated` | 已终止 |

### B.6 账户类型
| 值 | 说明 |
|----|------|
| `real` | 实盘账户 |
| `simulated` | 模拟账户 |

### B.7 交易信号状态
| 值 | 说明 |
|----|------|
| `pending` | 待审批 |
| `approved` | 已批准 |
| `rejected` | 已拒绝 |
| `submitted` | 已报单（订单已提交） |
| `partial_filled` | 部分成交 |
| `filled` | 全部成交 |
| `cancelled` | 已撤销 |

### B.8 订单状态
| 值 | 说明 |
|----|------|
| `pending_submit` | 待提交 |
| `submitted` | 已提交 |
| `accepted` | 已受理 |
| `partial_filled` | 部分成交 |
| `filled` | 全部成交 |
| `cancelling` | 撤单中 |
| `cancelled` | 已撤销 |
| `rejected` | 被拒绝 |
| `error` | 异常 |

### B.9 订单类型
| 值 | 说明 |
|----|------|
| `limit` | 限价单 |
| `market` | 市价单 |
| `twap` | 时间加权平均价格算法单 |
| `vwap` | 成交量加权平均价格算法单 |
| `iceberg` | 冰山订单 |

### B.10 数据源类型
| 值 | 说明 |
|----|------|
| `builtin` | 内置兜底（本地CSV+仿真） |
| `tqsdk` | 天勤量化 |
| `xtquant` | 迅投 miniQMT |
| `ctp` | CTP 期货 |
| `akshare` | AKShare |
| `myquant` | 掘金量化 |
| `joinquant` | 聚宽 |
| `ricequant` | 米筐 |
| `tushare` | Tushare |
| `futu` | 富途证券 |
| `tiger` | 老虎证券 |
| `ib` | 盈透证券 |
| `tickflow` | TickFlow |
| `oes` | 宽睿OES |
| `sina` | 新浪财经 |
| `sohu` | 搜狐财经 |
| `tencent` | 腾讯财经 |
| `crypto` | 加密货币交易所 |

### B.11 交易接口类型
| 值 | 说明 |
|----|------|
| `ctp` | CTP 期货 |
| `tqsdk` | 天勤（交易） |
| `xtquant` | 迅投 miniQMT |
| `myquant` | 掘金量化 |
| `futu` | 富途 |
| `tiger` | 老虎 |
| `ib` | 盈透 |
| `oes` | 宽睿OES |
| `crypto` | 币所 |

### B.11b 交易接口账户模式
| 值 | 说明 |
|----|------|
| `builtin_sim` | 内置仿真交易（本地模拟，无外部依赖） |
| `external_sim` | 外部仿真交易（第三方模拟环境，如CTP SimNow） |
| `real` | 实盘交易 |

### B.12 回测记录来源类型
| 值 | 说明 |
|----|------|
| `strategy_instance` | 策略实例快速回测 |
| `strategy_combo` | 策略组合快速回测 |
| `trade_plan` | 交易计划回测（计划回测） |

### B.12b 回测任务状态
| 值 | 说明 |
|----|------|
| `pending` | 待执行 |
| `running` | 运行中 |
| `completed` | 已完成 |
| `failed` | 执行失败 |

### B.12c 回测交易方向
| 值 | 说明 |
|----|------|
| `long` | 做多 |
| `short` | 做空 |

### B.12d 回测交易状态
| 值 | 说明 |
|----|------|
| `Closed` | 已平仓 |
| `Open` | 持仓中 |

### B.13 风险告警级别
| 值 | 说明 |
|----|------|
| `info` | 信息 |
| `warning` | 警告 |
| `critical` | 严重 |
| `emergency` | 紧急（触发自动处置） |

---

## 附录C：品牌VI规范手册

### C.1 品牌标识

**Logo 图形**：
- 主体为字母“A”的几何三角形，向上汇聚，象征趋势上升。
- 内部嵌入江恩角度线扇骨（1×1, 1×2, 2×1），从顶点向下发散，代表多维度分析。
- 右下角点缀量子点/数据流，呼应“Quant”量化属性。
- 配色：渐变蓝紫（`#1E6FFF` → `#7B2FF7`）。

**Logo 组合**：
- 图形 + 中文“吉宽” + 英文“AgiQuant”，横向排列。
- 深色背景使用反白版本。

**最小尺寸**：高度不低于 24px，保证清晰度。

**安全间距**：Logo 四周留白不小于图形高度的 1/2。

### C.2 色彩规范

| 色彩 | 色值 | 应用场景 |
|------|------|----------|
| 主色-科技蓝 | `#1E6FFF` | 主按钮、强调文字、导航 active 状态 |
| 辅色-深蓝 | `#0A1F44` | 深色主题背景、卡片背景 |
| 辅色-金色（江恩） | `#D4A843` | 江恩角度线、关键价位、VIP标记 |
| 功能色-翠绿 | `#00C853` | 上涨、盈利、买入、运行正常 |
| 功能色-橙红 | `#FF5252` | 下跌、亏损、卖出、告警 |
| 中性-背景白 | `#F5F6FA` | 浅色主题背景 |
| 中性-文字灰 | `#B0B8C8` | 次要文字、边框 |

**深色主题页面**：默认背景 `#0A1F44`，卡片 `#112240`，文字 `#E0E6ED`。

### C.3 字体规范

| 场景 | 中文 | 英文/数字 | 字号示例 |
|------|------|-----------|----------|
| 网页标题 | PingFang SC Medium | Inter SemiBold | 24px / 20px |
| 网页正文 | PingFang SC Regular | Inter Regular | 14px |
| App 界面 | 系统默认 | SF Pro (iOS) / Roboto (Android) | 跟随系统 |
| 代码/数据 | 思源等宽 | JetBrains Mono | 13px |
| 品牌专用 | 吉宽定制黑体 | AgiQuant 定制几何体 | - |

### C.4 图形资产

**图标风格**：线性图标，2px 描边，圆角端点，与品牌蓝紫色调一致。

**吉祥物**（可选）：“吉吉”（Jiji），一只戴科技眼镜、手持江恩角度尺的狐狸。用于新手引导、帮助页面、404页面。

**加载动画**：江恩角度线从“A”中心向外发散的动态效果，循环。

### C.5 产品界面应用

| 位置 | 品牌呈现 |
|------|----------|
| 登录页 | Logo 居中，下方“吉宽——让量化交易更宽广”，背景融入江恩暗纹 |
| 顶部导航 | 左侧 Logo+吉宽+AgiQuant，右侧用户头像 |
| 浏览器标签 | Favicon 为 A 三角，标题“吉宽 - AgiQuant” |
| 加载页 | Logo 发散动画 + “吉时入手，宽行天下” |
| 导出的报表 | 页眉 Logo + “吉宽量化交易管理平台”，页脚“让量化交易更宽广” |
| App 图标 | A+江恩线图形在深蓝背景 |
| App 启动屏 | Logo + “吉宽” + Slogan |

### C.6 品牌声音

- 对外宣传：中文名“吉宽”，英文名“AgiQuant”，产品全称“吉宽量化交易管理平台”。
- 功能命名：可使用“吉”字头，如“吉眼·AI扫描”、“吉盘·AI解盘”、“吉策·组合管理”。

---

## 附录D：API详细文档（完整端点列表）

**注**：完整交互式 API 文档将在开发时由 FastAPI 自动生成（Swagger UI）。本附录列出所有已实现端点及业务含义。

**认证方式**：JWT Bearer Token（Header: `Authorization: Bearer <token>`）

**路由架构**：
- 认证类路由：`/api/auth/*` （直接挂载，不使用 v1 前缀）
- 业务类路由：`/api/v1/*` （通过 v1 路由聚合）
- WebSocket 路由：`/api/v1/ws/*`

---

### D.1 认证与用户（前缀：`/api`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/api/auth/captcha` | 获取图形验证码（SVG） | 否 |
| POST | `/api/auth/login` | 登录，返回 JWT token | 否 |
| POST | `/api/auth/refresh` | 刷新 token | 是 |
| POST | `/api/auth/logout` | 登出 | 是 |
| GET | `/api/auth/me` | 获取当前用户信息 | 是 |
| GET | `/api/auth/users` | 获取用户列表（管理员） | 是 |

---

### D.2 行情数据（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/market/kline/{symbol}` | K线数据（period: 1m/5m/15m/30m/1h/4h/1d/1w） | 是 |
| GET | `/market/tick/{symbol}` | 单品种实时行情（Tick） | 是 |
| GET | `/market/intraday/{symbol}` | 当日分时数据 | 是 |
| WS | `/ws/market/{symbol}` | WebSocket 实时行情推送（10Hz） | 是 |

---

### D.3 策略管理（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/strategy/list` | 策略模板列表（按分类/状态筛选） | 是 |
| GET | `/strategy/plugins` | 策略插件列表 | 是 |
| GET | `/strategy/{id}/status` | 策略状态查询 | 是 |
| POST | `/strategy/{id}/start` | 启动策略 | 是 |
| POST | `/strategy/{id}/stop` | 停止策略 | 是 |
| POST | `/strategy/{id}/pause` | 暂停策略 | 是 |
| POST | `/strategy/{id}/resume` | 恢复策略 | 是 |
| POST | `/strategy/{id}/mode` | 切换策略运行模式 | 是 |
| GET/POST | `/strategy/{id}/params` | 策略参数查看/设置 | 是 |

---

### D.3b 策略实例（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/strategy/instances` | 策略实例列表 | 是 |
| POST | `/strategy/instances` | 创建策略实例 | 是 |
| PUT | `/strategy/instances/{id}` | 更新策略实例 | 是 |
| DELETE | `/strategy/instances/{id}` | 删除策略实例 | 是 |
| POST | `/strategy/instances/{id}/backtest` | 策略实例快速回测 | 是 |

---

### D.3c 策略组合（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/strategy/combos` | 策略组合列表 | 是 |
| POST | `/strategy/combos` | 创建策略组合 | 是 |
| DELETE | `/strategy/combos/{id}` | 删除策略组合 | 是 |

---

### D.3d 自定义策略（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| POST | `/custom_strategy/save` | 保存自定义策略代码 | 是 |
| POST | `/custom_strategy/{id}/verify` | 验证策略语法 | 是 |
| POST | `/custom_strategy/{id}/deploy` | 部署策略到环境 | 是 |

---

### D.4 回测管理（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| POST | `/backtest/tasks` | 创建回测任务 | 是 |
| GET | `/backtest/tasks` | 回测任务列表（按用户/实例筛选） | 是 |
| GET | `/backtest/tasks/{task_id}` | 回测详情（含完整结果 JSON + 交易明细） | 是 |
| DELETE | `/backtest/tasks/{task_id}` | 删除回测任务（级联删除交易明细） | 是 |
| GET | `/backtest/tasks/{task_id}/report` | 生成回测报告 HTML | 是 |

---

### D.5 参数优化（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| POST | `/optimizer/run` | 执行参数优化（Optuna） | 是 |
| GET | `/optimizer/history` | 优化历史（按品种筛选） | 是 |
| POST | `/optimizer/portfolio` | 组合优化（最大夏普/最小波动） | 是 |

---

### D.6 因子研究（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/factor/list` | 因子库列表（按分类筛选） | 否 |
| GET | `/factor/{factor_name}` | 因子详情 | 否 |
| POST | `/factor/register` | 注册自定义因子 | 否 |
| POST | `/factor/evaluate` | 评估因子有效性（IC/IR/分组收益） | 否 |
| GET | `/factor/builtin/technical` | 获取内置技术因子（17个） | 否 |
| GET | `/factor/builtin/fundamental` | 获取内置基本面因子（16个） | 否 |

---

### D.7 交易管理（前缀：`/api/v1`）

#### D.7.1 交易模板

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/trade/templates` | 交易模板列表 | 是 |
| POST | `/admin/trade/templates` | 创建交易模板 | 是 |
| DELETE | `/admin/trade/templates/{id}` | 删除交易模板 | 是 |

#### D.7.2 账户管理

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/accounts/` | 账户列表 | 是 |
| POST | `/accounts/` | 创建账户（含凭证加密） | 是 |

#### D.7.3 交易计划

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/trade/plans` | 交易计划列表 | 是 |
| POST | `/admin/trade/plans` | 创建交易计划 | 是 |
| GET | `/admin/trade/plans/{id}` | 计划详情 | 是 |
| POST | `/admin/trade/plans/{id}/{action}` | 计划操作（start/pause/resume/stop） | 是 |

#### D.7.4 订单管理（OMS）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/orders` | 订单列表 | 是 |
| POST | `/orders` | 创建订单（手动下单） | 是 |
| DELETE | `/orders/{order_id}` | 撤销订单 | 是 |

### D.7.5 持仓管理

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/positions/list` | 持仓列表 | 是 |
| GET | `/positions/summary` | 持仓汇总（总成本/市值/盈亏） | 是 |
| GET | `/positions/{symbol}` | 单品种持仓详情 | 是 |
| POST | `/positions/sync` | 同步持仓 | 是 |
| POST | `/positions/close` | 平仓 | 是 |

### D.7.6 交易信号

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/trade/signals` | 信号列表（按状态/计划/品种筛选） | 是 |
| POST | `/admin/trade/signals/{id}/approve` | 批准信号 | 是 |
| POST | `/admin/trade/signals/{id}/reject` | 拒绝信号 | 是 |
| PUT | `/admin/trade/signals/{id}` | 修改信号 | 是 |
| POST | `/admin/trade/signals/batch-approve` | 批量批准 | 是 |
| POST | `/admin/trade/signals/batch-reject` | 批量拒绝 | 是 |

#### D.7.7 成交明细

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/trade/executions` | 成交明细查询（按时间/品种/方向/计划筛选） | 是 |

---

### D.8 风控管理（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/risk/rules` | 风控规则列表 | 是 |
| POST | `/risk/rules` | 创建风控规则 | 是 |
| POST | `/risk/rules/{id}/enable` | 启用风控规则 | 是 |
| POST | `/risk/rules/{id}/disable` | 禁用风控规则 | 是 |
| DELETE | `/risk/rules/{id}` | 删除风控规则 | 是 |
| GET | `/risk/monitor` | 风险监控数据 | 是 |
| GET | `/risk/circuit-breaker` | 熔断规则列表 | 是 |
| POST | `/risk/circuit-breaker` | 创建熔断规则 | 是 |
| POST | `/risk/circuit-breaker/{id}/reset` | 重置熔断规则 | 是 |

---

### D.9 投资组合与归因（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/portfolio/summary` | 投资组合摘要 | 是 |
| GET | `/portfolio/equity` | 权益曲线（按天数） | 是 |
| GET | `/attribution/report` | 归因分析报告 | 是 |

---

### D.10 报告管理（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| POST | `/report/generate` | 生成报告 | 是 |
| GET | `/report/list` | 报告列表 | 是 |
| GET | `/report/schedules` | 报告定时任务列表 | 是 |
| POST | `/report/schedule` | 创建报告定时任务 | 是 |
| DELETE | `/report/schedule/{id}` | 删除报告定时任务 | 是 |

---

### D.11 配置管理（前缀：`/api/v1`）

#### D.11.1 数据源管理

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/config/datasources` | 数据源列表（含状态） | 是 |
| POST | `/config/datasources/{name}/check` | 测试数据源连接 | 是 |
| POST | `/config/datasources/{name}/enable` | 启用数据源 | 是 |
| POST | `/config/datasources/{name}/disable` | 禁用数据源 | 是 |
| PUT | `/config/datasources/{name}/config` | 保存数据源配置 | 是 |
| GET | `/config/datasources/{name}/config-template` | 获取数据源配置模板 | 是 |

#### D.11.2 交易接口管理

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/config/trading_interfaces` | 交易接口列表（含状态） | 是 |
| POST | `/config/trading_interfaces/{name}/check` | 测试交易接口连接 | 是 |
| PUT | `/config/trading_interfaces/{name}/config` | 保存交易接口配置 | 是 |
| GET | `/config/trading_interfaces/{name}/config-template` | 获取交易接口配置模板 | 是 |

#### D.11.3 交易接口配置（CRUD）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/trading-interface-configs` | 交易接口配置列表 | 是 |
| POST | `/admin/trading-interface-configs` | 创建交易接口配置 | 是 |
| PUT | `/admin/trading-interface-configs/{id}` | 更新交易接口配置 | 是 |
| DELETE | `/admin/trading-interface-configs/{id}` | 删除交易接口配置 | 是 |

#### D.11.4 网关优先级

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/gateway/priorities` | 网关优先级配置 | 是 |
| POST | `/admin/gateway/priorities` | 保存网关优先级 | 是 |
| GET | `/admin/gateway/routing-status` | 网关路由状态 | 是 |
| GET | `/admin/gateway/default-priorities` | 网关默认优先级 | 是 |
| POST | `/admin/gateway/reset-priorities` | 重置网关优先级 | 是 |

#### D.11.5 第三方凭证

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/config/third_party/list` | 第三方凭证列表 | 是 |
| POST | `/config/third_party/save` | 保存第三方凭证 | 是 |
| DELETE | `/config/third_party/{id}` | 删除第三方凭证 | 是 |

---

### D.12 品种与搜索（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/symbol/list` | 品种代码列表 | 否 |
| GET | `/symbol-search/search?q=xxx` | 智能品种搜索（需q参数） | 是 |
| GET | `/symbol-search/resolve` | 解析品种代码 | 是 |
| GET | `/symbol-search/main-contract` | 查询主力合约 | 否 |
| GET | `/symbol-search/data-sources` | 查询品种可用数据源 | 否 |

---

### D.13 费用计算（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/fee/calculate` | 计算交易手续费 | 是 |
| GET | `/fee/config` | 手续费配置查询 | 是 |

---

### D.14 消息通知（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/notification/list` | 通知列表 | 是 |
| POST | `/notification/read` | 标记已读 | 是 |

---

### D.15 策略导出（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| POST | `/export/strategy` | 导出策略配置 | 是 |

---

### D.16 审计日志（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/audit/logs` | 审计日志查询（分页） | 是 |

---

### D.17 健康检查（前缀：`/api/v1`）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/health/` | 系统健康检查 | 否 |

---

### D.18 管理后台汇总（前缀：`/api/v1/admin`）

管理后台 API 为前端 Vue3 提供一站式数据接口，复用 v1 业务逻辑层。除上列 `/admin/trade/*`、`/admin/trading-interface-configs`、`/admin/gateway/*` 外，还包括：

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| GET | `/admin/dashboard/stats` | 仪表盘统计数据 | 是 |
| GET | `/admin/dashboard/returns` | 仪表盘收益曲线 | 是 |
| GET | `/admin/dashboard/allocation` | 仪表盘资产配置 | 是 |
| GET | `/admin/market/indices` | 重要股指行情 | 是 |
| GET | `/admin/market/data` | 行情列表（分页） | 是 |
| POST | `/admin/market/batch-tick` | 批量实时行情 | 是 |
| GET | `/admin/market/sectors` | 市场板块树 | 是 |
| GET | `/admin/market/ai-analysis/{symbol}` | AI解盘分析 | 是 |
| GET | `/admin/kline/data` | K线数据（管理端） | 是 |
| GET | `/admin/kline/tick/{symbol}` | 品种实时Tick | 是 |
| GET | `/admin/strategy/list` | 策略列表 | 是 |
| POST | `/admin/strategy/{id}/{action}` | 策略操作（start/stop/pause/resume） | 是 |
| GET | `/admin/strategy/plugins` | 策略插件 | 是 |
| GET | `/admin/strategy/instances` | 策略实例列表 | 是 |
| POST | `/admin/strategy/instances` | 创建策略实例 | 是 |
| PUT | `/admin/strategy/instances/{id}` | 更新策略实例 | 是 |
| DELETE | `/admin/strategy/instances/{id}` | 删除策略实例 | 是 |
| GET | `/admin/strategy/combos` | 策略组合列表 | 是 |
| POST | `/admin/strategy/combos` | 创建策略组合 | 是 |
| DELETE | `/admin/strategy/combos/{id}` | 删除策略组合 | 是 |
| POST | `/admin/custom-strategy/save` | 保存自定义策略 | 是 |
| POST | `/admin/custom-strategy/{id}/verify` | 验证自定义策略 | 是 |
| POST | `/admin/custom-strategy/{id}/deploy` | 部署自定义策略 | 是 |
| POST | `/admin/backtest/run` | 执行回测 | 是 |
| GET | `/admin/backtest/tasks` | 回测任务列表 | 是 |
| POST | `/admin/optimizer/run` | 执行参数优化 | 是 |
| GET | `/admin/optimizer/history` | 优化历史 | 是 |
| GET | `/admin/portfolio/summary` | 投资组合摘要 | 是 |
| GET | `/admin/portfolio/equity` | 权益曲线 | 是 |
| GET | `/admin/attribution/data` | 归因分析 | 是 |
| GET | `/admin/risk/rules` | 风控规则列表 | 是 |
| POST | `/admin/risk/rules` | 创建风控规则 | 是 |
| POST | `/admin/risk/rules/{id}/enable` | 启用风控规则 | 是 |
| POST | `/admin/risk/rules/{id}/disable` | 禁用风控规则 | 是 |
| DELETE | `/admin/risk/rules/{id}` | 删除风控规则 | 是 |
| GET | `/admin/risk/monitor` | 风险监控 | 是 |
| GET | `/admin/risk/circuit-breaker` | 熔断规则列表 | 是 |
| POST | `/admin/risk/circuit-breaker` | 创建熔断规则 | 是 |
| POST | `/admin/risk/circuit-breaker/{id}/reset` | 重置熔断规则 | 是 |
| POST | `/admin/report/generate` | 生成报告 | 是 |
| GET | `/admin/report/list` | 报告列表 | 是 |
| GET | `/admin/report/schedules` | 定时报告列表 | 是 |
| POST | `/admin/report/schedule` | 创建定时报告 | 是 |
| DELETE | `/admin/report/schedule/{id}` | 删除定时报告 | 是 |
| GET | `/admin/config/list` | 系统配置 | 是 |
| GET | `/admin/datasource/list` | 数据源列表 | 是 |
| POST | `/admin/datasource/{name}/check` | 测试数据源 | 是 |
| POST | `/admin/datasource/{name}/enable` | 启用数据源 | 是 |
| POST | `/admin/datasource/{name}/disable` | 禁用数据源 | 是 |
| PUT | `/admin/datasource/{name}/config` | 保存数据源配置 | 是 |
| GET | `/admin/datasource/{name}/config-template` | 数据源配置模板 | 是 |
| GET | `/admin/trading-interface/list` | 交易接口列表 | 是 |
| POST | `/admin/trading-interface/{name}/check` | 测试交易接口 | 是 |
| PUT | `/admin/trading-interface/{name}/config` | 保存交易接口配置 | 是 |
| GET | `/admin/trading-interface/{name}/config-template` | 交易接口配置模板 | 是 |
| GET | `/admin/third-party/list` | 第三方凭证列表 | 是 |
| POST | `/admin/third-party/save` | 保存第三方凭证 | 是 |
| DELETE | `/admin/third-party/{id}` | 删除第三方凭证 | 是 |
| GET | `/admin/factor/list` | 因子列表 | 是 |
| POST | `/admin/factor/evaluate` | 评估因子 | 是 |
| POST | `/admin/factor/register` | 注册因子 | 是 |
| GET | `/admin/account/list` | 账户列表 | 是 |
| GET | `/admin/order/list` | 订单列表 | 是 |
| GET | `/admin/position/list` | 持仓列表 | 是 |
| GET | `/admin/notification/list` | 通知列表 | 是 |
| GET | `/admin/audit/list` | 审计日志 | 是 |
| POST | `/admin/export` | 策略导出 | 是 |
| GET | `/admin/ai/models/external` | 外部AI模型列表 | 是 |
| POST | `/admin/ai/models/external` | 添加外部AI模型 | 是 |
| DELETE | `/admin/ai/models/external/{id}` | 删除外部AI模型 | 是 |

---

### D.19 WebSocket 端点汇总

| 协议 | 路径 | 说明 |
|------|------|------|
| WS | `/api/v1/ws/market/{symbol}` | 实时行情推送（10Hz），支持动态订阅/取消订阅 |
| WS | `/api/v1/ws/trade` | 实时交易推送（信号/订单/持仓），自动订阅 trade.* 主题 |
| WS | `/api/v1/ws/monitor` | 实时监控推送（风控/策略/通知），自动订阅 risk.*/monitor.*/notification 主题 |
| HTTP | `/api/v1/ws/subscriptions` | 查询当前订阅状态 |
| HTTP | `/api/v1/ws/subscribe/{symbol}` | HTTP方式查看订阅信息（引导使用WS） |
| HTTP | `/api/v1/ws/unsubscribe/{symbol}` | HTTP方式查看取消订阅信息 |

---

**附录完**
*本文档为 AgiQuant 产品开发与验收的唯一权威依据，任何变更须经评审并更新版本记录。*
