# AgiQuant 后端功能设计说明书

**文档版本**：V1.0
**制定日期**：2026年6月24日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0
**文档位置**：`docs/01-核心文档/AgiQuant 后端功能设计说明书.md`


## 第一章：文档概述

### 1.1 编写目的

本文档旨在全面、系统地阐述 AgiQuant 量化交易系统后端的功能设计，包括：

1. **架构设计**：系统的分层架构、模块划分和设计原则
2. **核心流程**：从行情获取到策略执行的完整交易闭环
3. **模块详解**：每个模块的职责、核心类/函数和关键逻辑
4. **数据模型**：数据库表结构和业务实体设计
5. **接口设计**：API 路由和 WebSocket 通信协议
6. **扩展机制**：如何扩展数据源、交易接口和策略插件

### 1.2 适用范围

本文档适用于：
- 系统开发者：理解系统架构，进行功能开发和维护
- 架构师：评估系统设计，进行技术决策
- 新成员：快速了解系统全貌，缩短上手时间
- 技术评估者：审查系统设计的合理性和完整性


## 第二章：系统架构总览

### 2.1 分层架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             用户层 (User Layer)                             │
│                    Web控制台  │  手机App  │  小程序                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                             接入层 (Access Layer)                           │
│              REST API (FastAPI)  │  WebSocket  │  JWT认证                   │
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
| **懒加载** | 第三方适配器仅在首次调用时初始化，启动快，按需加载 |
| **安全导入** | 缺少依赖包仅警告，不阻断系统启动 |
| **插件化** | 策略、数据源、交易接口均可插拔扩展 |
| **多租户隔离** | 所有数据表包含 `user_id`，用户数据完全隔离 |
| **配置即代码** | 环境变量管理所有配置，敏感信息加密存储 |
| **乐观锁** | 关键资源（风控规则、策略实例）使用 `version` 字段防并发 |

### 2.3 技术栈

| 层级 | 技术 | 版本 | 说明 |
|------|------|------|------|
| Web框架 | FastAPI | 0.115.0+ | 高性能异步API框架 |
| ASGI服务器 | Uvicorn | 0.30.0+ | 标准ASGI服务器 |
| ORM | SQLAlchemy | 2.0.36+ | 支持同步/异步双模式 |
| 数据库 | SQLite/MariaDB/PostgreSQL | - | 开发/生产灵活切换 |
| 数据处理 | Pandas/NumPy | 2.2.0+/2.0.0+ | K线数据处理和分析 |
| 回测 | VectorBT | 0.25.0+ | 向量化高速回测 |
| 优化 | Optuna | 3.6.0+ | 贝叶斯参数优化 |
| 日志 | Loguru | 0.7.2+ | 结构化日志+脱敏 |
| 加密 | cryptography | 43.0.0+ | AES-256-GCM |


## 第三章：核心业务流程

### 3.1 完整交易闭环

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            完整交易闭环流程                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    1. 行情获取 (Data Layer)                          │    │
│  │  数据源工厂 → 模拟/第三方数据源 → 实时行情WebSocket → K线数据缓存    │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    2. 信号生成 (Strategy Layer)                      │    │
│  │  策略引擎 → 信号检测器 (RDP/双底/突破/缺口) → 信号确认器 → AI确认   │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    3. 风控检查 (Risk Layer)                         │    │
│  │  仓位限制 → 单笔最大金额 → 每日亏损 → 交易频率 → 黑名单 → 熔断     │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    4. 订单执行 (Execution Layer)                    │    │
│  │  执行器工厂 → TqSdk/CTP/XTQuant/IB → 订单路由 → 成交回报            │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    5. 持仓管理 (Position Layer)                     │    │
│  │  持仓更新 → 盈亏计算 → 权益曲线 → 每日快照                          │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    6. 绩效分析 (Analysis Layer)                     │    │
│  │  归因分析 → Brinson归因 → 风险指标 → 报告生成 → 通知推送             │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 策略生命周期

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           策略生命周期流程                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │  创建    │───→│  配置    │───→│  激活    │───→│  运行    │             │
│  │ (实例化) │    │ (参数)   │    │ (启动)   │    │ (监控)   │             │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘             │
│       │              │              │              │                        │
│       ▼              ▼              ▼              ▼                        │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │  回测    │    │  实盘    │    │  暂停    │    │  停止    │             │
│  │ (验证)   │    │ (模拟)   │    │ (维护)   │    │ (退出)   │             │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘             │
│                                                                             │
│  状态流转:                                                                  │
│  draft → verified → active → running → paused → stopped → inactive         │
│                    (部署)    (启动)    (暂停)    (停止)    (卸载)            │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.3 数据流

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              数据流全景图                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  外部数据源 ──→ 数据源适配器 ──→ 数据源工厂 ──→ 策略引擎                    │
│  (Tushare/     (标准化接口)    (自动路由)     (信号计算)                    │
│   AKShare/                                                      │           │
│   TqSdk)                                                        ▼           │
│                                                                  订单       │
│  用户配置 ──→ 配置中心 ──→ 策略实例 ──→ 执行器工厂 ──→ 交易接口             │
│  (品种/参数)   (路由管理)   (运行态)      (按品种路由)   (CTP/TqSdk)        │
│                                                                             │
│  成交回报 ──→ 订单管理 ──→ 持仓管理 ──→ 投资组合 ──→ 数据库                 │
│  (WebSocket)  (状态更新)   (盈亏计算)    (权益汇总)   (持久化)              │
│                                                                             │
│  历史数据 ──→ 回测引擎 ──→ 绩效分析 ──→ 报告生成 ──→ 通知推送               │
│  (本地CSV)    (VectorBT)   (归因)       (PDF/Excel)  (企微/钉钉/邮件)      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```


## 第四章：应用入口与配置层（src/main.py + src/config/）

### 4.1 应用入口（src/main.py）

**职责**：FastAPI 应用创建、路由注册、中间件配置

**核心逻辑**：

```python
# 1. 创建 FastAPI 应用
app = FastAPI(title="AgiQuant", version="5.3.0")

# 2. CORS 中间件（域名白名单可配置）
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS)

# 3. 注册路由
app.include_router(auth_router, prefix="/api")      # 认证
app.include_router(v1_router, prefix="/api")        # v1 API
app.include_router(ws_market_router, prefix="/api/v1")  # WebSocket

# 4. 健康检查
@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "5.3.0"}
```

**设计要点**：
- 启动时不加载任何第三方数据源 SDK
- 所有适配器采用懒加载，首次调用时动态导入
- 健康检查不依赖外部服务

### 4.2 配置管理（src/config/）

| 文件 | 职责 | 核心配置项 |
|------|------|------------|
| `settings.py` | 环境变量加载 | 数据库、日志、策略参数、第三方API密钥 |
| `config_center.py` | 数据源/交易接口路由 | 按品种动态切换数据源 |
| `trading_hours.py` | 交易时段管理 | 各市场交易时段、节假日判断 |
| `fee_calculator.py` | 费用计算 | 股票佣金/印花税、期货手续费/保证金 |
| `futures_config_manager.py` | 期货配置 | 保证金率、手续费、合约乘数 |

**关键配置项**：
```python
# settings.py 核心配置
AITRADING_MASTER_KEY  # AES-256-GCM 主密钥
HISTORY_DATA_SIMULATION_ENABLED  # 历史数据仿真开关
DATABASE_URL  # 数据库连接
DATA_ROOT  # 数据根目录
STRATEGY_PLUGIN_DIR  # 策略插件目录
```


## 第五章：API层（src/api/）

### 5.1 API 模块总览

| 模块 | 文件 | 核心功能 | 主要路由 |
|------|------|----------|----------|
| 认证 | `auth_api.py` | JWT登录/登出/刷新 | `/api/auth/*` |
| 投资组合 | `portfolio_api.py` | 组合概览/权益曲线/持仓 | `/api/v1/portfolio/*` |
| 策略管理 | `strategy_api.py` | 策略列表/启停/参数 | `/api/v1/strategy/*` |
| 策略实例 | `strategy_instance_api.py` | 实例CRUD/激活/回测 | `/api/v1/strategy/instances/*` |
| 自定义策略 | `custom_strategy_api.py` | 在线编辑/验证/部署 | `/api/v1/custom_strategy/*` |
| 配置管理 | `config_api.py` | 数据源/交易接口切换 | `/api/v1/config/*` |
| 配置状态 | `config_status_api.py` | 13数据源+8交易接口状态 | `/api/v1/config/data_sources` |
| 第三方配置 | `third_party_config_api.py` | 加密配置管理 | `/api/v1/config/third_party/*` |
| 行情数据 | `market_api.py` | K线/分时/Tick数据 | `/api/v1/market/*` |
| WebSocket | `ws_market_api.py` | 实时行情推送 | `ws://.../ws/market/{symbol}` |
| 订单管理 | `order_api.py` | 创建/撤单/查询（幂等） | `/api/v1/orders/*` |
| 持仓管理 | `position_api.py` | 持仓查询/同步 | `/api/v1/positions/*` |
| 风控管理 | `risk_api.py` | 规则管理/熔断/监控 | `/api/v1/risk/*` |
| 回测 | `backtest_api.py` | 回测执行/结果查询 | `/api/v1/backtest/*` |
| 参数优化 | `optimizer_api.py` | Optuna优化/组合优化 | `/api/v1/optimizer/*` |
| 归因分析 | `attribution_api.py` | Brinson/品种/信号归因 | `/api/v1/attribution/*` |
| 报告生成 | `report_api.py` | 多格式报告/定时报告 | `/api/v1/report/*` |
| 通知管理 | `notification_api.py` | 消息列表/已读/配置 | `/api/v1/notification/*` |
| 因子管理 | `factor_api.py` | 因子列表/评估/注册 | `/api/v1/factor/*` |
| 审计日志 | `audit_api.py` | 日志查询/导出 | `/api/v1/audit/*` |
| 健康检查 | `health_api.py` | 组件健康状态 | `/api/v1/health/*` |
| 策略导出 | `export_api.py` | JSON/Backtrader/vnpy/miniQMT | `/api/v1/export/*` |

### 5.2 认证模块（auth_api.py）

**核心流程**：
```
用户登录 → 验证用户名/密码 → 生成JWT Token → 设置HttpOnly Cookie → 返回用户信息
```

**安全设计**：
- Token 存储在 `HttpOnly` Cookie（防 XSS 读取）
- `Secure` + `SameSite=lax`（防 CSRF）
- Access Token 15分钟过期，Refresh Token 7天
- 密码 SHA256 加密存储（生产环境建议 bcrypt）

### 5.3 WebSocket 行情模块（ws_market_api.py）

**订阅管理**：
```python
# 全局订阅状态
_subscribers: Dict[str, Set[WebSocket]]  # symbol → websocket集合
_push_tasks: Dict[str, asyncio.Task]     # symbol → 推送任务

# 按需订阅机制（仅订阅用户真正需要的品种）
# 触发场景：自选列表/策略品种/K线图/分时图
```

**推送频率**：10Hz（每100ms推送一次）


## 第六章：数据源层（src/core/data/）

### 6.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_data_source.py` | 数据源抽象基类（定义统一接口） |
| `data_source_factory.py` | 数据源工厂（懒加载+自动路由） |
| `data_source_health.py` | 健康检查与自动重连 |
| `simulated_adapter.py` | 模拟数据源（完全自包含，无外部依赖） |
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

### 6.2 数据源工厂（data_source_factory.py）

**懒加载机制**：
```python
_adapter_imports = [
    ('myquant', 'src.core.data.myquant_adapter', 'MyQuantDataSource'),
    ('tqsdk', 'src.core.data.tqsdk_adapter', 'TqSdkDataSource'),
    # ...
]

def _ensure_adapter_loaded(self, name: str):
    # 使用 __import__ 动态导入
    module = __import__(module_path, fromlist=[class_name])
    self._source_classes[name] = getattr(module, class_name)
```

**调用流程**：
```
get_data_source(symbol)
    ↓
ConfigCenter.get_data_source(symbol)  # 获取配置的数据源
    ↓
_ensure_adapter_loaded(source_name)   # 动态加载
    ↓
_get_source(source_name)              # 创建实例（首次认证）
    ↓
返回数据源实例
```

### 6.3 模拟数据源（simulated_adapter.py）

**核心功能**：
1. **历史K线合规加工**：提取统计特征 → 高斯Copula生成仿真数据 → 无法逆向还原
2. **实时行情仿真**：基于最后交易日数据，使用OU过程动态生成

**配置开关**：
```env
HISTORY_DATA_SIMULATION_ENABLED=true  # true=仿真模式（合规）
```


## 第七章：回测引擎（src/core/backtest/）

### 7.1 模块总览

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

### 7.2 VectorBT 回测流程

```python
def run_backtest(self, df, symbol, strategy_func, params):
    # 1. 生成信号
    signals = strategy_func(df, params)
    
    # 2. 获取手续费配置
    config = fee_calculator.get_config_for_backtest(symbol)
    
    # 3. 执行回测
    pf = vbt.Portfolio.from_signals(
        df['close'],
        entries=signals.get('buy'),
        exits=signals.get('sell'),
        init_cash=100000.0,
        fee=fee_rate,
        slippage=1
    )
    
    # 4. 返回指标
    return pf.stats()
```

### 7.3 事件驱动回测流程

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


## 第八章：策略引擎（src/core/strategy/）

### 8.1 模块总览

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

### 8.2 策略基类（base_strategy.py）

```python
class BaseStrategy(ABC):
    STRATEGY_ID: str = "base_strategy"
    STRATEGY_NAME: str = "基础策略"
    
    @abstractmethod
    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理 - 子类必须实现"""
        pass
    
    def create_signal(self, symbol, action, price, confidence, ...):
        """创建交易信号"""
        return TradingSignal(...)
```

### 8.3 信号检测器（signals.py）

| 检测方法 | 说明 | 返回值 |
|----------|------|--------|
| `detect_top_reversal_day()` | 顶部反转信号日 | 0/1 |
| `detect_bottom_reversal_day()` | 底部反转信号日 | 0/1 |
| `detect_double_bottom()` | 双底形态 | 0/1 |
| `detect_breakout()` | 突破老顶 | 0/1 |
| `detect_exhaustion_gap()` | 衰竭缺口 | 0/1 |

**优先级**：反转信号日 > 衰竭缺口 > 双底 > 突破

### 8.4 多策略组合（strategy_ensemble.py）

| 模式 | 说明 |
|------|------|
| `PARALLEL` | 所有策略独立运行，加权综合信号 |
| `VOTING` | 多数一致才执行 |
| `MASTER_SLAVE` | 主策略定方向，从策略定仓位 |
| `HIERARCHICAL` | 根据市场状态选择主导策略 |


## 第九章：交易执行层（src/core/execution/）

### 9.1 模块总览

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

### 9.2 订单监控器（order_monitor.py）

**核心功能**：
1. 监控待成交订单（每5秒检查）
2. 超时自动撤单（默认30秒）
3. 自动重发（最多3次）

### 9.3 执行器工厂（executor_factory.py）

与数据源工厂采用相同的懒加载机制，按品种自动路由到对应的交易接口。


## 第十章：风控管理（src/core/analysis/risk_metrics.py + src/api/risk_api.py）

### 10.1 风控规则类型

| 规则类型 | 说明 | 参数 |
|----------|------|------|
| `position_limit` | 仓位限制 | `max_position_ratio`, `max_single_position` |
| `max_order_value` | 单笔最大金额 | `max_value` |
| `daily_max_loss` | 每日最大亏损 | `max_loss`, `max_loss_ratio` |
| `trade_frequency_limit` | 交易频率限制 | `max_trades`, `time_window` |
| `blacklist` | 黑名单管理 | `blacklist_symbols` |
| `stop_loss_profit` | 止损止盈 | `stop_loss_ratio`, `take_profit_ratio` |

### 10.2 熔断机制

| 级别 | 说明 | 触发动作 |
|:----:|------|----------|
| 预警 | 阈值接近 | 仅通知 |
| 限制 | 阈值达到 | 禁止新开仓 |
| 暂停 | 阈值超过 | 禁止所有交易 |
| 紧急 | 严重超标 | 强制平仓 |

### 10.3 乐观锁并发控制

```sql
UPDATE risk_rules 
SET is_active = 1, version = version + 1
WHERE id = :id AND version = :version  -- 乐观锁条件
```

如果 `version` 不匹配，返回 409 冲突错误。


## 第十一章：AI模块（src/core/ai/）

### 11.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_ai_model.py` | AI模型基类（统一接口） |
| `sklearn_model.py` | scikit-learn模型（默认） |
| `lstm_model.py` | PyTorch LSTM（可选） |
| `kronos_adapter.py` | Kronos金融大模型适配器 |

### 11.2 信号预测流程

```
K线数据 → 特征工程 → 模型预测 → 信号转换 → 策略确认
```

**特征工程**：收益率、移动平均线、RSI、波动率、成交量比率

### 11.3 Kronos 适配器

**OHLC 后处理校验**：
```python
# 确保 high >= max(open, close) 且 low <= min(open, close)
df['high'] = df[['open', 'high', 'low', 'close']].max(axis=1)
df['low'] = df[['open', 'high', 'low', 'close']].min(axis=1)
```


## 第十二章：因子层（src/core/factors/）

### 12.1 模块总览

| 文件 | 说明 |
|------|------|
| `factor_registry.py` | 因子注册中心（单例） |
| `factor_engine.py` | 因子计算引擎（带LRU缓存） |
| `builtin_factors.py` | 33个内置因子 |

### 12.2 内置因子（33个）

**技术面因子（17个）**：
RSI, MACD, BOLL, ADX, ATR, CCI, KDJ, BIAS, DMI, TRIX, PSY, MOMENTUM, MFI, OBV, VOL_RATIO, BB_WIDTH, Aroon

**基本面因子（16个）**：
PE_TTM, PB, PS_TTM, PCF, PEG, ROE, ROA, GrossMargin, NetMargin, DebtRatio, RevenueGrowth, ProfitGrowth, MarketCap, FloatCap, FreeFloat, DividendYield

### 12.3 因子评估

| 指标 | 说明 |
|------|------|
| IC (Rank IC) | 因子值与未来收益的秩相关系数 |
| IC (Pearson) | 因子值与未来收益的皮尔逊相关系数 |
| 分组收益 | 按因子值分5组的平均收益 |
| 单调性 | 分组收益是否单调 |


## 第十三章：通知层（src/core/notification/）

### 13.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_notifier.py` | 通知基类 |
| `notification_gateway.py` | 通知网关（统一入口） |
| `event_listener.py` | 事件监听器 |
| `wecom_notifier.py` | 企业微信机器人 |
| `dingtalk_notifier.py` | 钉钉机器人 |
| `email_notifier.py` | SMTP邮件 |
| `sms_notifier.py` | 短信（预留） |

### 13.2 通知流程

```
系统事件 → EventListener → NotificationGateway → 用户配置 → 并行发送
                                                    ↓
                                         站内/企微/钉钉/邮件/短信
```

### 13.3 支持的事件类型

| 事件 | 触发条件 |
|------|----------|
| `trade_filled` | 订单成交 |
| `trade_cancelled` | 订单撤销 |
| `risk_triggered` | 风控触发 |
| `strategy_started` | 策略启动 |
| `strategy_stopped` | 策略停止 |
| `system_alert` | 系统告警 |


## 第十四章：沙箱层（src/core/sandbox/）

### 14.1 DockerSandbox

**功能**：在Docker容器中隔离执行自定义策略

**资源限制**：
- 内存：256MB
- CPU：0.5核
- 网络：完全隔离（`network_disabled=True`）
- 超时：10秒


## 第十五章：存储层（src/core/storage/）

### 15.1 数据库表清单（16张表）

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


## 第十六章：安全设计

### 16.1 加密体系

```
主密钥 (AITRADING_MASTER_KEY)
    ↓ PBKDF2 (100000次迭代, Salt)
AES-256-GCM 密钥
    ↓ 加密
第三方配置 / 账户密码 / 自定义策略代码
```

### 16.2 认证体系

```
用户登录 → JWT签发 → HttpOnly Cookie存储
    ↓
每个请求 → Cookie验证 → 用户身份 → 权限校验
    ↓
权限校验 → require_permission("resource:action")
```

### 16.3 多租户隔离

所有用户数据表包含 `user_id` 字段，API查询强制添加 `user_id = current_user.id` 条件，确保数据完全隔离。


## 第十七章：扩展机制

### 17.1 新增数据源

```python
# 1. 创建适配器类
class NewDataSource(BaseDataSource):
    def get_history(self, ...): ...
    def get_full_tick(self, ...): ...

# 2. 注册到工厂
_adapter_imports.append(('new_source', 'module.path', 'NewDataSource'))
```

### 17.2 新增策略插件

```python
# 1. 创建策略类（放在 src/strategies/）
class MyStrategy(BaseStrategy):
    STRATEGY_ID = "my_strategy"
    def on_bar(self, bar): ...

# 2. 系统自动加载（PluginLoader）
```

### 17.3 新增通知渠道

```python
# 1. 继承 BaseNotifier
class NewNotifier(BaseNotifier):
    async def send(self, ...): ...

# 2. 注册到网关
notification_gateway.register_notifier('new_channel', NewNotifier())
```


## 第十八章：性能优化

### 18.1 缓存策略

| 缓存类型 | 实现 | 说明 |
|----------|------|------|
| 因子计算 | LRU Cache | 避免重复计算 |
| 品种注册表 | 内存缓存 | 启动时加载 |
| 数据库查询 | SQLAlchemy 缓存 | 连接池 |

### 18.2 懒加载

- 第三方适配器：首次调用时动态导入
- 策略插件：首次调用时扫描目录
- 数据库连接：首次查询时建立

### 18.3 异步处理

- FastAPI 异步路由
- WebSocket 异步推送
- 通知异步发送


## 第十九章：总结

AgiQuant 后端系统具备以下核心能力：

1. **数据层**：13个数据源 + 17种K线周期 + 合规仿真
2. **策略层**：20个内置策略 + 自定义策略开发 + 多策略组合
3. **回测层**：VectorBT + 事件驱动双引擎 + 组合回测
4. **执行层**：8个交易接口 + 订单幂等 + 超时监控
5. **风控层**：6种规则 + 4级熔断 + 乐观锁
6. **因子层**：33个内置因子 + IC/IR评估
7. **通知层**：7个渠道 + 事件驱动自动触发
8. **安全层**：AES-256-GCM + JWT HttpOnly + RBAC


**文档结束**
