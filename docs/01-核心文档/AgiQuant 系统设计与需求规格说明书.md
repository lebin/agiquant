# AgiQuant（吉宽）量化交易管理平台  
## 系统设计与需求规格说明书 V3.0（完整版）

| 属性 | 内容 |
|------|------|
| 文档编号 | AGQ-SPEC-2026-V3 |
| 版本 | 3.0 |
| 状态 | 正式发布 |
| 日期 | 2026-06-27 |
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
- 详情：绩效指标表、资金曲线、回撤曲线、月度热力图、交易明细、持仓分析。
- **保存为交易模板**：计划回测优秀时可一键提取配置生成模板。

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
- 支持行情源：TqSdk、miniQMT、CTP、AKShare、Sina期货、Sohu股指、Tencent A股、富途、老虎、IB、币所WS等。
- 配置：类型选择后动态加载字段，测试连接，设置品种优先级（拖拽排序）。
- 健康检查：延迟、时效性、错误率，自动降级/恢复。

#### 3.7.2 交易接口管理
- 支持：CTP (`openctp-ctp>=6.7.11.0`)、miniQMT、TqSdk、富途、老虎、IB、币所等。
- 配置凭证，测试连接，主备接口设置。

#### 3.7.3 因子库管理
- 系统预置因子（技术指标、基本面、行情统计、WorldQuant Alpha、江恩因子）。
- 用户自定义因子：表达式编辑器，语法高亮，样例数据预览。
- 覆盖率监控，批量导入导出。

#### 3.7.4 AI模型管理
- **Kronos状态**：内嵌推理服务心跳、显存占用、延迟。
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

### 5.3 架构图
```
Vue 3 Web / PWA
        ↓ HTTP/WebSocket
FastAPI 单体应用
├─ 行情网关 (内部模块)
├─ 交易网关 (内部模块)
├─ 策略引擎 (内部模块)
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
```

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
- 行情：`ws://host/ws/market?token=xxx` → 订阅品种，推送标准化 MarketData
- 交易：`ws://host/ws/trade?token=xxx` → 信号推送、订单状态更新
- 监控：`ws://host/ws/monitor?token=xxx` → 账户风险度、接口状态

### 7.3 统一行情适配器接口（内部）
```python
class MarketDataAdapter:
    async def get_realtime(self, symbol: str) -> MarketData
    async def get_history(self, symbol: str, start: datetime, end: datetime, freq: str) -> List[MarketData]
```

### 7.4 统一交易适配器接口（内部）
```python
class TradeAdapter:
    async def submit_order(self, order: OrderRequest) -> Order
    async def cancel_order(self, order_id: str) -> bool
    async def query_position(self, symbol: str) -> Position
    async def query_account(self) -> AccountInfo
```

---

## 8. 行情与交易网关

### 8.1 行情网关数据源矩阵（局部）

| 数据源 | 市场 | 实时 | 历史K线 | Tick | 依赖 |
|--------|------|:----:|:----:|:----:|------|
| TqSdk | 期货 | ✅ | ✅ | ✅ | tqsdk |
| miniQMT | A股 | ✅ | ✅ | ✅ | xtquant |
| CTP | 期货 | ✅ | ❌ | ❌ | openctp-ctp |
| AKShare | 全市场 | ✅ | ✅ | ❌ | akshare |
| Sina | 期货 | ✅ | ❌ | ❌ | HTTP |
| Tencent | A股 | ✅ | ❌ | ❌ | HTTP |

优先级默认值：期货实时（TqSdk > CTP > Sina > AKShare），A股实时（miniQMT > Tencent > AKShare）。支持页面拖拽调整。

### 8.2 交易网关接口矩阵（局部）

| 接口 | 市场 | 下单 | 撤单 | 持仓 | 穿透式 | 依赖 |
|------|------|:--:|:--:|:--:|:-----:|------|
| CTP | 期货 | ✅ | ✅ | ✅ | ✅ | openctp-ctp |
| TqSdk | 期货 | ✅ | ✅ | ✅ | ❌ | tqsdk |
| miniQMT | A股 | ✅ | ✅ | ✅ | ❌ | xtquant |
| 富途 | 港股/美股 | ✅ | ✅ | ✅ | ❌ | futu-api |
| IB | 全球 | ✅ | ✅ | ✅ | ❌ | ib_insync |

下单前风控检查：资金充足、仓位上限、涨跌停、自成交、频率限制。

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
- 日线回测（10年50标的）< 5秒。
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

### 14.1 功能验收
- 策略研发全流程（因子→回测→模板→计划→模拟→实盘）状态正确，数据一致。
- 信号审批：策略产生信号 → App推送 → 审批 → 订单 → 成交 → 持仓更新。
- 风控处置：回撤超限 → 告警 → 自动暂停计划 → 消息推送成功。
- 江恩策略：至少3个江恩模板可正确产生信号并回测。
- AI功能：解盘、市场扫描、预测返回合理结果并含风险提示。
- 多账户复用：同一模板可在不同账户生成独立交易计划，绩效隔离。

### 14.2 非功能验收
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
| `tqsdk` | 天勤量化 |
| `miniqmt` | 迅投 miniQMT |
| `ctp` | CTP 期货 |
| `akshare` | AKShare |
| `sina` | 新浪财经 |
| `sohu` | 搜狐财经 |
| `tencent` | 腾讯财经 |
| `futu` | 富途证券 |
| `tiger` | 老虎证券 |
| `ib` | 盈透证券 |
| `crypto` | 加密货币交易所 |

### B.11 交易接口类型
| 值 | 说明 |
|----|------|
| `ctp` | CTP 期货 |
| `tqsdk` | 天勤（交易） |
| `miniqmt` | 迅投 miniQMT |
| `futu` | 富途 |
| `tiger` | 老虎 |
| `ib` | 盈透 |
| `crypto` | 币所 |

### B.12 回测记录来源类型
| 值 | 说明 |
|----|------|
| `strategy_instance` | 策略实例快速回测 |
| `strategy_combo` | 策略组合快速回测 |
| `trade_plan` | 交易计划回测（计划回测） |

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

## 附录D：API详细文档（核心端点列表）

**注**：完整交互式 API 文档将在开发时由 FastAPI 自动生成（Swagger UI）。本附录仅列出核心端点及业务含义。

**公共前缀**：`/api/v1`

**认证方式**：JWT Bearer Token（Header: `Authorization: Bearer <token>`）

---

### D.1 认证与用户

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/auth/login` | 登录，返回 token |
| POST | `/auth/refresh` | 刷新 token |
| POST | `/auth/logout` | 登出，token 失效 |
| GET | `/users/me` | 获取当前用户信息 |
| PUT | `/users/me/password` | 修改密码 |

---

### D.2 行情数据

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/market/realtime?symbol=000001.SZ` | 获取单品种实时行情 |
| GET | `/market/batch_realtime?s=000001.SZ,000002.SZ` | 批量实时行情 |
| GET | `/market/klines?symbol=000001.SZ&freq=1d&start=2020-01-01&end=2020-12-31` | 历史K线 |
| GET | `/market/tick?symbol=rb888&date=2024-01-15` | 历史Tick数据 |
| GET | `/market/sectors` | 获取市场板块树 |
| POST | `/market/watchlist` | 管理自选列表 |
| WS | `/ws/market?token=xxx` | 订阅实时行情推送 |

---

### D.3 策略管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/strategy/templates` | 策略模板列表 |
| GET | `/strategy/templates/{id}` | 模板详情 |
| POST | `/strategy/instances` | 创建策略实例 |
| GET | `/strategy/instances` | 实例列表 |
| PUT | `/strategy/instances/{id}` | 编辑实例 |
| POST | `/strategy/instances/{id}/backtest` | 实例快速回测 |
| POST | `/strategy/combos` | 创建策略组合 |
| GET | `/strategy/combos` | 组合列表 |
| POST | `/strategy/combos/{id}/backtest` | 组合快速回测 |
| GET | `/strategy/backtests` | 回测记录列表 |
| GET | `/strategy/backtests/{id}` | 回测详情（含资金曲线、交易明细） |
| POST | `/strategy/backtests/{id}/save-template` | 回测结果保存为交易模板 |
| POST | `/strategy/optimize` | 提交参数优化任务 |
| GET | `/strategy/optimize/{job_id}` | 查看优化进度/结果 |

---

### D.4 因子研究

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/factor/list` | 因子库列表 |
| POST | `/factor/create` | 创建自定义因子 |
| PUT | `/factor/{id}` | 编辑因子 |
| GET | `/factor/{id}/analysis` | 单因子IC/分层回测分析 |
| POST | `/factor/synthesize` | 因子合成 |
| GET | `/factor/coverage` | 因子覆盖率数据 |

---

### D.5 交易管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/trade/templates` | 创建交易模板 |
| GET | `/trade/templates` | 模板列表 |
| PUT | `/trade/templates/{id}` | 更新模板（生成新版本） |
| POST | `/trade/templates/{id}/plans` | 从模板生成交易计划 |
| GET | `/trade/accounts` | 账户列表 |
| POST | `/trade/accounts` | 添加账户（含凭证加密存储） |
| GET | `/trade/plans` | 交易计划列表 |
| PUT | `/trade/plans/{id}/mode` | 切换计划运行模式 |
| POST | `/trade/plans/{id}/start` | 启动计划 |
| POST | `/trade/plans/{id}/pause` | 暂停计划 |
| GET | `/trade/signals` | 信号列表 |
| PUT | `/trade/signals/{id}/approve` | 审批通过信号 |
| PUT | `/trade/signals/{id}/reject` | 拒绝信号 |
| GET | `/trade/orders` | 订单列表（OMS） |
| POST | `/trade/orders` | 手动下单 |
| DELETE | `/trade/orders/{id}` | 撤销订单 |
| GET | `/trade/positions` | 持仓列表 |
| POST | `/trade/positions/{id}/close` | 平仓 |
| PUT | `/trade/positions/{id}/stop` | 修改止损止盈 |
| GET | `/trade/executions` | 成交明细查询 |
| WS | `/ws/trade?token=xxx` | 交易信号与订单状态推送 |

---

### D.6 报告

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/report/account/{account_id}/performance` | 账户绩效 |
| GET | `/report/plan/{plan_id}/performance` | 计划绩效 |
| POST | `/report/account/{account_id}/export` | 导出账户报告（PDF/Excel） |
| POST | `/report/plan/{plan_id}/export` | 导出计划报告 |

---

### D.7 配置与监控

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST | `/config/datasources` | 数据源配置 |
| GET/POST | `/config/trade-interfaces` | 交易接口配置 |
| GET/POST | `/config/ai-models` | AI模型配置 |
| GET | `/monitor/strategies` | 策略监控摘要 |
| GET | `/monitor/risk` | 资金风险监控数据 |
| GET | `/monitor/interfaces` | 接口连接状态 |
| GET | `/monitor/system` | 系统资源监控（管理员） |
| WS | `/ws/monitor?token=xxx` | 监控实时推送 |

---

### D.8 系统管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST/PUT/DELETE | `/admin/users` | 用户CRUD |
| GET/POST/PUT/DELETE | `/admin/roles` | 角色CRUD |
| GET | `/admin/audit-logs` | 审计日志查询 |

---

**附录完**
*本文档为 AgiQuant 产品开发与验收的唯一权威依据，任何变更须经评审并更新版本记录。*
