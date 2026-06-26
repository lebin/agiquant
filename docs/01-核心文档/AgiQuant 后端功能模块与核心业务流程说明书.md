# AgiQuant 后端功能模块与核心业务流程说明书

**文档版本**：V2.0
**制定日期**：2026年6月25日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0
**技术方案**：FastAPI + Django Admin（统一用户管理）


## 第一章：文档概述

### 1.1 文档定位

本文档全面、系统地阐述 AgiQuant 量化交易系统后端的功能模块、核心业务流程和架构设计。V2.0 版本基于 **FastAPI + Django Admin 统一用户管理**方案，后端业务逻辑保持不变，用户认证由 Django 统一管理。

### 1.2 技术架构总览

| 组件 | 技术 | 说明 |
|------|------|------|
| **Web框架** | FastAPI | 高性能异步API框架 |
| **管理后台** | Django Admin + django-simpleui | 内部管理界面 |
| **ORM** | SQLAlchemy + Django ORM | 共用同一数据库 |
| **认证** | Django 统一用户管理 | Admin 用 Session，App 用 JWT |
| **部署** | 单服务（FastAPI 挂载 Django） | 统一端口 8000 |
| **数据处理** | Pandas/NumPy | K线数据处理 |
| **回测** | VectorBT | 向量化高速回测 |
| **优化** | Optuna | 贝叶斯参数优化 |
| **加密** | cryptography | AES-256-GCM |


## 第二章：系统架构

### 2.1 分层架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             用户层                                         │
│         Web控制台  │  手机App  │  小程序  │  第三方系统                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                             接入层                                         │
│              REST API (FastAPI)  │  WebSocket  │  统一认证                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                             业务层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐             │
│  │ 策略引擎 │ │ 回测引擎 │ │ 执行引擎 │ │ 风控引擎 │ │ 分析引擎 │             │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘             │
├─────────────────────────────────────────────────────────────────────────────┤
│                             数据层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 存储层   │ │ 缓存层   │ │ 因子库   │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                             集成层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 交易接口 │ │ 通知渠道 │ │ AI模型   │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                             Django Admin（内部管理）                       │
│  用户管理  │  角色管理  │  业务数据管理  │  系统监控                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心设计原则

| 原则 | 说明 |
|------|------|
| **懒加载** | 第三方适配器仅在首次调用时初始化 |
| **安全导入** | 缺少依赖包仅警告，不阻断系统启动 |
| **插件化** | 策略、数据源、交易接口均可插拔扩展 |
| **多租户隔离** | 所有数据表包含 `user_id`，用户数据完全隔离 |
| **统一用户管理** | Django 统一管理用户，FastAPI 通过 JWT 调用 Django 认证 |
| **乐观锁** | 关键资源使用 `version` 字段防并发 |


## 第三章：统一认证架构

### 3.1 认证架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          统一认证架构                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    Django 用户表 (auth_user)                         │    │
│  │  唯一用户来源：Admin 用户 + App 用户                                │    │
│  │  username │ password │ is_active │ is_staff │ is_superuser         │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│              ┌─────────────────────┴─────────────────────┐                  │
│              ▼                                           ▼                  │
│  ┌───────────────────────────┐       ┌───────────────────────────────┐     │
│  │      Django Admin         │       │      FastAPI JWT 认证         │     │
│  │  Session + Cookie 认证    │       │  authenticate(username, pwd)  │     │
│  │  用户: 运营/管理员        │       │  用户: App/小程序/第三方      │     │
│  └───────────────────────────┘       └───────────────────────────────┘     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 认证方式对比

| 接入端 | 认证方式 | 用户来源 | 说明 |
|--------|----------|----------|------|
| **Web (Admin)** | Django Session + Cookie | Django `auth_user` | 浏览器管理后台 |
| **App/小程序** | JWT Token | Django `auth_user` | 移动端 API 调用 |
| **第三方系统** | API Key（预留） | Django `auth_user` | 系统间集成 |

### 3.3 用户角色与权限

| 角色 | 权限范围 | 说明 |
|------|----------|------|
| **超级管理员** | `is_superuser=True`, `is_staff=True` | 所有权限 |
| **运营人员** | `is_staff=True` | 管理业务数据 |
| **只读观察员** | `is_staff=True`, 只读权限 | 仅查看数据 |
| **App 用户** | `is_staff=False`, `is_active=True` | 仅 App 访问 |


## 第四章：应用入口与配置层

### 4.1 应用入口（src/main.py）

**职责**：FastAPI 应用创建、路由注册、Django Admin 挂载

**核心逻辑**：
```python
# 1. 创建 FastAPI 应用
app = FastAPI(title="AgiQuant", version="5.3.0")

# 2. CORS 中间件
app.add_middleware(CORSMiddleware, ...)

# 3. 注册 API 路由
app.include_router(v1_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(ws_market_router, prefix="/api/v1")

# 4. ★ 挂载 Django Admin
app.mount("/admin", WSGIMiddleware(django_app))

# 5. 健康检查
@app.get("/health")
async def health_check(): ...
```

**访问路径**：
| 路径 | 说明 |
|------|------|
| `/admin` | Django Admin 管理后台 |
| `/api/v1/*` | FastAPI 业务 API |
| `/api/auth/*` | 认证 API（App/小程序登录） |
| `/health` | 健康检查 |

### 4.2 配置管理（src/config/）

| 文件 | 职责 | 核心配置项 |
|------|------|------------|
| `settings.py` | 环境变量加载 | 数据库、日志、策略参数、第三方API密钥 |
| `admin_settings.py` | Django Admin 配置 | Admin 数据库、密钥、认证配置 |
| `config_center.py` | 数据源/交易接口路由 | 按品种动态切换数据源 |
| `trading_hours.py` | 交易时段管理 | 各市场交易时段、节假日判断 |
| `fee_calculator.py` | 费用计算 | 股票佣金/印花税、期货手续费/保证金 |
| `futures_config_manager.py` | 期货配置 | 保证金率、手续费、合约乘数 |


## 第五章：API 接口层

### 5.1 API 模块总览（28个）

| 模块 | 文件 | 核心功能 |
|------|------|----------|
| 认证 | `auth_api.py` | JWT Token 认证（App/小程序） |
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
| 消息通知 | `notification_api.py` | 消息管理/配置 |
| 因子管理 | `factor_api.py` | 因子库管理 |
| 审计日志 | `audit_api.py` | 日志查询/导出 |

### 5.2 认证模块（auth_api.py）

**职责**：App/小程序 JWT Token 认证

**核心流程**：
```
App 登录 → 调用 Django authenticate() → 验证用户 → 生成 JWT Token → 返回
后续请求 → 携带 Bearer Token → 解析 JWT → 获取用户
```

**接口**：
| 方法 | 路径 | 说明 |
|:----:|------|------|
| POST | `/api/auth/login` | 用户登录，返回 JWT Token |
| POST | `/api/auth/refresh` | 刷新 Token |

**用户验证**：
```python
from django.contrib.auth import authenticate

@router.post("/login")
async def app_login(username: str, password: str):
    user = authenticate(username=username, password=password)
    if not user:
        raise HTTPException(401, "用户名或密码错误")
    # 生成 JWT Token
    token = jwt.encode({"user_id": user.id, "username": user.username}, JWT_SECRET)
    return {"token": token}
```

### 5.3 WebSocket 行情模块（ws_market_api.py）

**功能**：
- 实时行情推送（10Hz）
- 按需订阅机制
- 断线自动重连

**订阅管理**：
```python
_subscribers: Dict[str, Set[WebSocket]]  # symbol → websocket集合
_push_tasks: Dict[str, asyncio.Task]     # symbol → 推送任务
```


## 第六章：数据源层

### 6.1 模块总览（16个数据源适配器）

| 数据源 | 市场覆盖 | 历史K线 | 实时行情 | 依赖包 |
|--------|---------|:-------:|:-------:|--------|
| **模拟数据源** | 国内期货、A股 | ✅ | ✅ | 无 |
| **TqSdk** | 国内期货 | ✅ | ✅ | `tqsdk` |
| **miniQMT** | 股票/基金/指数/期权 | ✅ | ✅ | `xtquant` |
| **CTP** | 国内期货 | ❌ | ✅ | `vnpy_ctp` |
| **MyQuant** | 股票/基金/期货 | ✅ | ✅ | `gm` |
| **JoinQuant** | 股票/期货/基金 | ✅ | ❌ | `jqdatasdk` |
| **RiceQuant** | 股票/期货 | ✅ | ✅ | `rqdatac` |
| **Tushare** | 股票/期货/基金 | ✅ | ⚠️ | `tushare` |
| **AKShare** | 股票/期货/基金 | ✅ | ✅ | `akshare` |
| **TickFlow** | 股票/期货（高频） | ✅ | ✅ | `tickflow` |
| **老虎证券** | 港股/美股/A股 | ✅ | ✅ | `tigeropen` |
| **富途证券** | 港股/美股/A股 | ✅ | ✅ | `futu-api` |
| **盈透证券** | 全球市场 | ✅ | ✅ | `ib_insync` |
| **宽睿OES** | 国内股票（极速） | ❌ | ✅ | 无 |

### 6.2 数据源工厂（data_source_factory.py）

**懒加载机制**：
```python
# 启动时只注册模拟数据源
_source_classes = {'simulated': SimulatedDataSource}

# 第三方适配器首次调用时动态加载
def _ensure_adapter_loaded(name: str):
    module = __import__(module_path, fromlist=[class_name])
    _source_classes[name] = getattr(module, class_name)
```

### 6.3 模拟数据源（simulated_adapter.py）

**核心功能**：
1. 历史K线合规加工：提取统计特征 → 高斯Copula生成仿真数据
2. 实时行情仿真：基于最后交易日数据，使用OU过程动态生成

**配置开关**：
```env
HISTORY_DATA_SIMULATION_ENABLED=true  # true=仿真模式（合规）
```


## 第七章：回测引擎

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
| `event_bus.py` | 事件总线 |
| `order_executor.py` | 模拟订单执行器 |
| `position_manager.py` | 模拟持仓管理器 |

### 7.2 回测指标

| 指标 | 说明 |
|------|------|
| 总收益率 | 回测期间总收益率 |
| 年化收益率 | 年化收益率 |
| 夏普比率 | 风险调整后收益 |
| 最大回撤 | 历史最大亏损幅度 |
| 胜率 | 盈利交易占比 |
| VaR | 在险价值 |
| CVaR | 条件在险价值 |
| 索提诺比率 | 只考虑下行风险 |
| 卡玛比率 | 年化收益/最大回撤 |

### 7.3 组合回测

**权重策略**：
- 等权重（Equal）
- 信号强度加权（Signal Weight）
- 风险平价（Risk Parity）
- 最大夏普（Max Sharpe）


## 第八章：策略引擎

### 8.1 20个内置策略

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

### 8.2 策略基类

```python
class BaseStrategy(ABC):
    STRATEGY_ID: str
    STRATEGY_NAME: str

    @abstractmethod
    def on_bar(self, bar: Bar) -> Optional[TradingSignal]:
        """K线事件处理 - 子类必须实现"""
        pass
```

### 8.3 信号检测器

| 检测方法 | 说明 |
|----------|------|
| `detect_top_reversal_day()` | 顶部反转信号日 |
| `detect_bottom_reversal_day()` | 底部反转信号日 |
| `detect_double_bottom()` | 双底形态 |
| `detect_breakout()` | 突破老顶 |
| `detect_exhaustion_gap()` | 衰竭缺口 |

### 8.4 多策略组合

| 模式 | 说明 |
|------|------|
| `PARALLEL` | 所有策略独立运行，加权综合 |
| `VOTING` | 多数一致才执行 |
| `MASTER_SLAVE` | 主策略定方向，从策略定仓位 |
| `HIERARCHICAL` | 根据市场状态选择主导策略 |


## 第九章：交易执行层

### 9.1 模块总览（9个执行器）

| 执行器 | 适用市场 | 下单 | 撤单 | 持仓 | 资金 |
|--------|---------|:---:|:---:|:---:|:---:|
| TqSdk | 国内期货 | ✅ | ✅ | ✅ | ✅ |
| CTP | 国内期货 | ✅ | ✅ | ✅ | ✅ |
| XTQuant | 国内股票 | ✅ | ✅ | ✅ | ✅ |
| MyQuant | 国内股票/期货 | ✅ | ✅ | ✅ | ✅ |
| 老虎证券 | 港股/美股 | ✅ | ✅ | ✅ | ❌ |
| 富途证券 | 港股/美股 | ✅ | ✅ | ✅ | ❌ |
| 盈透证券 | 全球市场 | ✅ | ✅ | ✅ | ✅ |
| 宽睿OES | 国内股票 | ✅ | ✅ | ✅ | ❌ |

### 9.2 执行器工厂（executor_factory.py）

与数据源工厂采用相同的懒加载机制，按品种自动路由到对应的交易接口。

### 9.3 订单监控器

**核心功能**：
1. 监控待成交订单（每5秒检查）
2. 超时自动撤单（默认30秒）
3. 自动重发（最多3次）


## 第十章：风控管理

### 10.1 风控规则类型（6种）

| 规则类型 | 说明 | 参数 |
|----------|------|------|
| `position_limit` | 仓位限制 | `max_position_ratio`, `max_single_position` |
| `max_order_value` | 单笔最大金额 | `max_value` |
| `daily_max_loss` | 每日最大亏损 | `max_loss`, `max_loss_ratio` |
| `trade_frequency_limit` | 交易频率限制 | `max_trades`, `time_window` |
| `blacklist` | 黑名单管理 | `blacklist_symbols` |
| `stop_loss_profit` | 止损止盈 | `stop_loss_ratio`, `take_profit_ratio` |

### 10.2 熔断机制（4级）

| 级别 | 动作 |
|:----:|------|
| 预警 | 仅通知 |
| 限制 | 禁止新开仓 |
| 暂停 | 禁止所有交易 |
| 紧急 | 强制平仓 |

### 10.3 乐观锁并发控制

```sql
UPDATE risk_rules 
SET is_active = 1, version = version + 1
WHERE id = :id AND version = :version
```


## 第十一章：AI模块

### 11.1 模块总览

| 文件 | 说明 |
|------|------|
| `base_ai_model.py` | AI模型基类 |
| `sklearn_model.py` | scikit-learn模型（默认） |
| `lstm_model.py` | PyTorch LSTM（可选） |
| `kronos_adapter.py` | Kronos金融大模型适配器 |

### 11.2 信号预测流程

```
K线数据 → 特征工程 → 模型预测 → 信号转换 → 策略确认
```


## 第十二章：因子层

### 12.1 内置因子（33个）

**技术面因子（17个）**：
RSI, MACD, BOLL, ADX, ATR, CCI, KDJ, BIAS, DMI, TRIX, PSY, MOMENTUM, MFI, OBV, VOL_RATIO, BB_WIDTH, Aroon

**基本面因子（16个）**：
PE_TTM, PB, PS_TTM, PCF, PEG, ROE, ROA, GrossMargin, NetMargin, DebtRatio, RevenueGrowth, ProfitGrowth, MarketCap, FloatCap, FreeFloat, DividendYield

### 12.2 因子评估

| 指标 | 说明 |
|------|------|
| IC (Rank IC) | 因子值与未来收益的秩相关系数 |
| IC (Pearson) | 皮尔逊相关系数 |
| 分组收益 | 按因子值分5组的平均收益 |
| 单调性 | 分组收益是否单调 |


## 第十三章：通知层

### 13.1 支持的事件类型

| 事件 | 触发条件 |
|------|----------|
| `trade_filled` | 订单成交 |
| `trade_cancelled` | 订单撤销 |
| `risk_triggered` | 风控触发 |
| `strategy_started` | 策略启动 |
| `strategy_stopped` | 策略停止 |
| `system_alert` | 系统告警 |

### 13.2 支持的通知渠道

| 渠道 | 说明 |
|------|------|
| 站内通知 | 消息中心 |
| 企业微信 | Webhook |
| 钉钉 | Webhook + 签名 |
| 邮件 | SMTP |
| 短信 | 预留接口 |


## 第十四章：存储层

### 14.1 数据库表清单（16张表）

| 表名 | 说明 |
|------|------|
| `orders` | 订单表 |
| `trades` | 交易记录表 |
| `positions` | 持仓快照表 |
| `daily_equity` | 每日权益表 |
| `funding_accounts` | 资金账户表 |
| `third_party_config` | 第三方配置表 |
| `strategy_instances` | 策略实例表 |
| `risk_rules` | 风控规则表 |
| `backtest_tasks` | 回测任务表 |
| `user_strategies` | 自定义策略表 |
| `factor_definitions` | 因子定义表 |
| `notifications` | 通知消息表 |
| `notification_configs` | 通知配置表 |
| `audit_logs` | 审计日志表 |
| `strategy_params` | 策略参数表 |
| `optimization_runs` | 优化运行记录表 |

### 14.2 数据库会话管理

**文件**：`src/core/storage/session.py`

```python
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖注入，提供数据库会话"""
    async with db_manager.get_async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```


## 第十五章：Django Admin 集成

### 15.1 概述

Django Admin 作为 AgiQuant 的内部管理后台，提供用户管理、角色管理和业务数据管理功能。

### 15.2 目录结构

```
src/admin/
├── __init__.py
├── manage.py                      # Django 管理工具
├── config/
│   ├── settings.py                # Django 配置
│   ├── urls.py                    # URL 路由
│   └── wsgi.py                    # WSGI 入口
├── apps/
│   └── core/
│       ├── models.py              # Django 模型（共用数据库）
│       └── admin.py               # Admin 注册
└── templates/
    └── admin/
        └── base_site.html         # 自定义模板
```

### 15.3 管理功能

| 模块 | 功能 | 访问路径 |
|------|------|----------|
| 用户管理 | CRUD、角色分配 | `/admin/auth/user/` |
| 策略实例 | 查看、搜索、筛选 | `/admin/apps/core/strategyinstance/` |
| 订单管理 | 查看、搜索、筛选 | `/admin/apps/core/order/` |
| 交易记录 | 查看交易明细 | `/admin/apps/core/trade/` |
| 每日权益 | 查看权益曲线 | `/admin/apps/core/dailyequity/` |
| 持仓快照 | 查看持仓历史 | `/admin/apps/core/position/` |
| 资金账户 | CRUD | `/admin/apps/core/fundingaccount/` |
| 回测任务 | 查看回测记录 | `/admin/apps/core/backtesttask/` |
| 风控规则 | CRUD | `/admin/apps/core/riskrule/` |
| 审计日志 | 查看（只读） | `/admin/apps/core/auditlog/` |

### 15.4 数据共享

Django ORM 与 FastAPI SQLAlchemy 共用同一数据库：
- 表结构由 SQLAlchemy 定义（`src/core/storage/orm/models.py`）
- Django 模型与之对应（`src/admin/apps/core/models.py`）
- 两者共用 `data/trading.db`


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

| 接入端 | 认证方式 | 用户来源 |
|--------|----------|----------|
| Web (Admin) | Django Session + Cookie | Django `auth_user` |
| App/小程序 | JWT Token | Django `auth_user` |
| 第三方 | API Key（预留） | Django `auth_user` |

### 16.3 多租户隔离

所有用户数据表包含 `user_id` 字段，API 查询强制添加 `user_id = current_user.id` 条件。


## 第十七章：扩展机制

### 17.1 新增数据源

```python
class NewDataSource(BaseDataSource):
    def get_history(self, ...): ...
    def get_full_tick(self, ...): ...

# 注册到工厂
_adapter_imports.append(('new_source', 'module.path', 'NewDataSource'))
```

### 17.2 新增策略插件

```python
class MyStrategy(BaseStrategy):
    STRATEGY_ID = "my_strategy"
    def on_bar(self, bar): ...

# 系统自动加载（PluginLoader）
```

### 17.3 新增通知渠道

```python
class NewNotifier(BaseNotifier):
    async def send(self, ...): ...

# 注册到网关
notification_gateway.register_notifier('new_channel', NewNotifier())
```


## 第十八章：性能优化

| 优化类型 | 实现方式 |
|----------|----------|
| 因子计算 | LRU Cache |
| 品种注册表 | 内存缓存 |
| 数据库查询 | SQLAlchemy 连接池 |
| 第三方适配器 | 懒加载 |
| 通知发送 | 异步并行 |


## 第十九章：核心业务流程

### 19.1 完整交易闭环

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

### 19.2 策略生命周期

```
创建(实例化) → 配置(参数) → 激活(启动) → 运行(监控)
                    ↓              ↓            ↓
                 回测(验证)     实盘(模拟)   暂停(维护)
                                              ↓
                                           停止(退出)

状态流转: draft → verified → active → running → paused → stopped → inactive
```

### 19.3 数据流

```
外部数据源 → 数据源适配器 → 数据源工厂 → 策略引擎
(Tushare/    (标准化接口)    (自动路由)   (信号计算)
 AKShare/                         |
 TqSdk)                           ▼
                             订单
用户配置 → 配置中心 → 策略实例 → 执行器工厂 → 交易接口
(品种/参数) (路由管理)  (运行态)   (按品种路由) (CTP/TqSdk)
                              |
成交回报 → 订单管理 → 持仓管理 → 投资组合 → 数据库
(WebSocket) (状态更新)  (盈亏计算)  (权益汇总)  (持久化)
                              |
历史数据 → 回测引擎 → 绩效分析 → 报告生成 → 通知推送
(本地CSV)   (VectorBT)  (归因)     (PDF/Excel) (企微/钉钉/邮件)
```


## 第二十章：总结

| 能力 | 说明 |
|------|------|
| **数据层** | 16个数据源 + 17种K线周期 + 合规仿真 |
| **策略层** | 20个内置策略 + 自定义策略 + 多策略组合 |
| **回测层** | VectorBT + 事件驱动双引擎 + 组合回测 |
| **执行层** | 9个交易接口 + 订单幂等 + 超时监控 |
| **风控层** | 6种规则 + 4级熔断 + 乐观锁 |
| **因子层** | 33个内置因子 + IC/IR评估 |
| **通知层** | 7个渠道 + 事件驱动自动触发 |
| **管理层** | Django Admin + django-simpleui + RBAC |


**文档结束**
