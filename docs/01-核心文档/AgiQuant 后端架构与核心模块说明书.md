# AgiQuant 后端架构与核心模块说明书

**文档版本**：V2.0
**制定日期**：2026年6月26日
**最后更新**：2026年6月27日
**项目名称**：AgiQuant（吉宽）
**系统版本**：V5.3.0
**技术方案**：FastAPI + Vue3 SPA + JWT 认证


## 第一章：文档概述

### 1.1 文档定位

本文档全面、系统地阐述 AgiQuant 量化交易系统后端的功能模块、API 接口、核心业务流程和架构设计。基于 **FastAPI + Vue3 SPA** 方案，所有管理功能通过 RESTful API 提供，前端使用 Vue3 单页应用。

### 1.2 技术架构总览

| 组件 | 技术 | 说明 |
|------|------|------|
| **Web框架** | FastAPI | 高性能异步API框架 |
| **管理后台** | Vue3 + Element Plus | 单页应用（SPA） |
| **ORM** | SQLAlchemy | 数据库ORM |
| **认证** | JWT (JSON Web Token) | 统一认证方案 |
| **前端构建** | Vite | 现代前端构建工具 |
| **部署** | 单服务（FastAPI 静态文件服务） | 统一端口 8000 |
| **数据处理** | Pandas/NumPy | K线数据处理 |
| **回测** | VectorBT | 向量化高速回测 |
| **优化** | Optuna | 贝叶斯参数优化 |
| **加密** | cryptography | AES-256-GCM |

### 1.3 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 管理后台 | `http://localhost:8000/` | Vue3 SPA 管理界面 |
| 后端 API | `http://localhost:8000/api/v1` | REST API 服务 |
| API 文档 | `http://localhost:8000/docs` | FastAPI 自动生成 Swagger |
| WebSocket | `ws://localhost:8000/api/v1/ws/market` | 实时行情推送 |
| 健康检查 | `http://localhost:8000/health` | 系统健康状态 |

### 1.4 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 超级管理员 | admin | admin123 |

> **说明**：用户通过 JWT 认证，登录后获取 Token 用于所有 API 调用。


## 第二章：系统架构

### 2.1 分层架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             用户层                                         │
│         Vue3 Web控制台  │  手机App  │  小程序  │  第三方系统                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                             接入层                                         │
│              REST API (FastAPI)  │  WebSocket  │  JWT 认证                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                             业务层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐             │
│  │ 策略引擎 │ │ 回测引擎 │ │ 执行引擎 │ │ 风控引擎 │ │ 分析引擎 │             │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘             │
├─────────────────────────────────────────────────────────────────────────────┤
│                             数据层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 数据源   │ │ 存储层   │ │ 缓存层   │ │ 因子库   │                         │
│  │(TqSdk/  │ │         │ │         │ │         │                         │
│  │TickFlow)│ │         │ │         │ │         │                         │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                             集成层                                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                         │
│  │ 14个数据源│ │ 9个交易接口│ │ 4个通知渠道│ │ AI模型   │                         │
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
| **统一认证** | JWT Token 统一认证，前端和App共用同一套API |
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

### 4.3 环境变量配置（.env文件）

完整的`.env`配置示例：

```env
# ==================== 核心配置 ====================
AITRADING_MASTER_KEY=your_master_key_here
DATABASE_URL=sqlite:///data/trading.db
DATA_ROOT=data/
STRATEGY_PLUGIN_DIR=src/strategies

# ==================== 服务器配置 ====================
SERVER_HOST=0.0.0.0
SERVER_PORT=8000

# ==================== 策略参数 ====================
INITIAL_CAPITAL=100000.0
MAX_RISK_PER_TRADE=0.05
STOP_LOSS_POINTS=3
MAX_DAILY_TRADES=5
MAX_DAILY_LOSS=5000.0
SIGNAL_CONFIRMATION_BARS=2
ORDER_TIMEOUT_SECONDS=30
MAX_RETRIES=3

# ==================== 日志配置 ====================
LOG_LEVEL=INFO

# ==================== 掘金量化 (token认证) ====================
GM_TOKEN=your_gm_token_here

# ==================== AI配置 ====================
USE_AI_CONFIRM=false
AI_MODEL_TYPE=sklearn
AI_CLASSIFIER_TYPE=random_forest

# ==================== TqSdk配置 ====================
TQ_USERNAME=your_tq_username
TQ_PASSWORD=your_tq_password
TQ_SIM_MODE=true

# ==================== miniQMT配置 ====================
XT_ACCOUNT_ID=your_xt_account_id
XT_PASSWORD=your_xt_password

# ==================== CTP配置 ====================
CTP_TD_ADDRESS=180.168.146.187:10100
CTP_MD_ADDRESS=180.168.146.187:10110
CTP_BROKER_ID=your_broker_id
CTP_USER_ID=your_user_id
CTP_PASSWORD=your_password
CTP_APP_ID=your_app_id
CTP_AUTH_CODE=your_auth_code

# ==================== Tushare配置 ====================
TUSHARE_TOKEN=your_tushare_token
```

### 4.4 依赖包安装

#### 最小安装（仅内置数据源）

```bash
pip install fastapi uvicorn sqlalchemy pandas numpy loguru cryptography
```

#### 完整安装

```bash
pip install -r requirements.txt
```

#### 按需安装

| 数据源/接口 | 安装命令 |
|-------------|----------|
| TqSdk | `pip install tqsdk>=3.7.1` |
| miniQMT | `pip install xtquant>=250516.1.1` |
| CTP | `pip install vnpy_ctp>=6.7.11` |
| MyQuant（掘金量化） | `pip install gm>=3.0.184` |
| JoinQuant | `pip install jqdatasdk>=1.0.0` |
| RiceQuant | `pip install rqdatac>=2.0.0` |
| Tushare | `pip install tushare>=1.4.0` |
| AKShare | `pip install akshare>=1.18.64` |
| 老虎证券 | `pip install tigeropen>=3.5.9` |
| 富途证券 | `pip install futu-api>=10.7.6708` |
| 盈透证券 | `pip install ib_insync>=0.9.86` |


## 第五章：API 接口层

### 5.1 API 模块总览（31个）

| 模块 | 文件 | 核心功能 |
|------|------|----------|
| 认证 | `auth_api.py` | JWT Token + 验证码认证 |
| 管理后台 | `admin_api.py` | Vue3前端专用API（30+端点） |
| 品种搜索 | `symbol_search_api.py` | 智能搜索/自动补全/数据源推荐 |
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

### 5.2 认证模块（auth_api.py）

**职责**：JWT Token 认证 + 验证码 + RBAC权限

**核心流程**：
```
获取验证码 → 用户输入验证码+用户名+密码 → 验证验证码 → 验证用户名密码 → 生成JWT Token → 返回
后续请求 → 携带 Bearer Token → 解析JWT → 获取用户信息和权限
```

**接口**：
| 方法 | 路径 | 说明 |
|:----:|------|------|
| GET | `/api/auth/captcha` | 获取SVG验证码 |
| POST | `/api/auth/login` | 用户登录（需验证码） |
| POST | `/api/auth/refresh` | 刷新 Token |
| POST | `/api/auth/logout` | 用户登出 |
| GET | `/api/auth/me` | 获取当前用户信息 |
| GET | `/api/auth/users` | 用户列表（需管理员权限） |
| POST | `/api/auth/users` | 创建用户（需管理员权限） |

**RBAC角色权限**：
| 角色 | 权限 |
|------|------|
| superadmin | 所有权限（*） |
| admin | 用户管理、策略、订单、风控、配置、报告 |
| trader | 策略、订单、持仓、风控读、报告读 |
| viewer | 所有只读权限 |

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


## 第六章：API 接口详细文档

> **本文档仅包含 API 架构概述，完整接口文档请参阅：**
> **《AgiQuant API 接口文档》**（docs/01-核心文档/AgiQuant API 接口文档.md）

### 6.1 接口架构概述

| 模块 | 文件 | 核心功能 |
|------|------|----------|
| 认证 | `auth_api.py` | JWT Token + 验证码认证 |
| 管理后台 | `admin_api.py` | Vue3前端专用API（30+端点） |
| 品种搜索 | `symbol_search_api.py` | 智能搜索/自动补全/数据源推荐 |
| 投资组合 | `portfolio_api.py` | 组合概览/权益曲线/持仓 |
| 策略管理 | `strategy_api.py` | 策略列表/启停/参数 |
| 行情数据 | `market_api.py` | K线/分时/Tick数据 |
| WebSocket | `ws_market_api.py` | 实时行情推送 |
| 订单管理 | `order_api.py` | 创建/撤单/查询 |
| 风控管理 | `risk_api.py` | 规则管理/熔断/监控 |
| 回测 | `backtest_api.py` | 回测执行/结果查询 |

### 6.2 认证方式

- **JWT Token**：所有业务接口使用 Bearer Token 认证
- **验证码**：登录时需要图形验证码（SVG格式）
- **RBAC权限**：4级角色权限控制（superadmin/admin/trader/viewer）

### 6.3 接口文档

完整的接口参数说明、请求示例、响应示例，请参阅：

**《AgiQuant API 接口文档》**

文件路径：`docs/01-核心文档/AgiQuant API 接口文档.md`

该文档包含：
- 6.1 接口分类总览
- 6.2 认证接口（登录/刷新/登出/验证码）
- 6.3 通用业务接口（投资组合/策略/行情/订单/风控/回测等）
- 6.4 App专用接口
- 6.5 Admin专用接口
- 6.6 WebSocket 接口
- 6.7 公开接口
- 6.8 接口分类汇总表

## 第七章：数据源与交易接口

### 7.1 概述

AgiQuant 通过**数据源适配器**和**交易执行器**两套独立的接口体系，实现行情数据获取与交易执行的解耦。所有适配器采用**懒加载**机制，系统启动时不加载任何第三方依赖，仅在首次调用时才动态导入。

### 7.2 设计原则

| 原则 | 说明 |
|------|------|
| **懒加载** | 启动时仅加载内置数据源，第三方适配器首次调用时动态导入 |
| **安全导入** | 缺少依赖包仅输出警告，不影响核心功能运行 |
| **故障自动切换** | 数据源连接失败时自动回退到内置数据源 |
| **配置加密存储** | 所有API密钥、密码等敏感信息使用AES-256-GCM加密 |

### 7.3 数据源适配器（14个）

| 数据源 | 市场覆盖 | 历史K线 | 实时行情 | 依赖包 |
|--------|---------|:-------:|:-------:|--------|
| **模拟数据源** | 国内期货、A股 | ✅ | ✅ 模拟 | 无 |
| **TqSdk** | 国内期货 | ✅ | ✅ | `tqsdk>=3.7.1` |
| **miniQMT** | 股票/基金/指数/期权 | ✅ | ✅ | `xtquant>=250516.1.1` |
| **CTP** | 国内期货 | ❌ | ✅ | `vnpy_ctp>=6.7.11` |
| **MyQuant** | 股票/基金/期货 | ✅ | ✅ | `gm>=3.0.184` |
| **JoinQuant** | 股票/期货/基金 | ✅ | ❌ | `jqdatasdk>=1.0.0` |
| **RiceQuant** | 股票/期货 | ✅ | ✅ | `rqdatac>=2.0.0` |
| **Tushare** | 股票/期货/基金 | ✅ | ⚠️ Pro版 | `tushare>=1.4.0` |
| **AKShare** | 股票/期货/基金 | ✅ | ✅ | `akshare>=1.18.64` |
| **TickFlow** | 股票/期货（高频） | ✅ | ✅ 需API Key | `tickflow>=0.1.0` |
| **老虎证券** | 港股/美股/A股 | ✅ | ✅ | `tigeropen>=3.5.9` |
| **富途证券** | 港股/美股/A股/基金 | ✅ | ✅ | `futu-api>=10.7.6708` |
| **盈透证券** | 全球股票/期货/外汇/期权 | ✅ | ✅ | `ib_insync>=0.9.86` |
| **宽睿OES** | 国内股票（极速） | ❌ | ✅ | 无（标准库） |

### 7.4 数据源工厂（data_source_factory.py）

**懒加载机制**：
```python
# 启动时只注册模拟数据源
_source_classes = {'simulated': SimulatedDataSource}

# 第三方适配器首次调用时动态加载
def _ensure_adapter_loaded(name: str):
    module = __import__(module_path, fromlist=[class_name])
    _source_classes[name] = getattr(module, class_name)
```

**故障回退**：
```python
# TqSdk/TickFlow失败时自动回退到模拟数据源
def _fallback_to_simulated(symbol, frequency, ...):
    simulated = SimulatedDataSource()
    return simulated.get_history(symbol, frequency, ...)
```

### 7.5 默认数据源配置

```json
{
  "default_data_source": {
    "futures": "tqsdk",
    "stock": "tickflow"
  }
}
```

**品种类型自动识别**：
- 期货：正则匹配（纯字母或字母+2-4位数字）+ FuturesConfigManager查表
- 股票：6位数字代码
- 基金：5位数字代码
- 指数：`zs_`前缀或已知指数代码

### 7.6 数据源详细说明

#### 7.6.1 TqSdk（天勤量化）

**配置**（`.env`文件）：
```env
TQ_USERNAME=your_username
TQ_PASSWORD=your_password
TQ_SIM_MODE=true   # true=模拟盘, false=实盘
```

**使用**：
```python
from src.core.data.data_source_factory import data_source_factory
source = data_source_factory.get_data_source("rb2501.SHFE")
df = source.get_history("rb2501.SHFE", "1d", "2025-01-01", "2025-12-31")
```

#### 7.6.2 TickFlow

**免费模式**：
```python
from tickflow import TickFlow
client = TickFlow.free()  # 无需API Key
data = client.klines.get(symbol="000001.SZSE", period="1d", count=500, as_dataframe=True)
```

**完整模式**（需API Key）：
```env
TICKFLOW_API_KEY=your_api_key
```

### 7.7 交易执行器（9个）

| 交易接口 | 适用市场 | 下单 | 撤单 | 持仓查询 | 穿透式监管 | 依赖包 |
|----------|---------|:---:|:---:|:-------:|:---------:|--------|
| **TqSdk** | 国内期货 | ✅ | ✅ | ✅ | ❌ | `tqsdk>=3.7.1` |
| **CTP** | 国内期货 | ✅ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| **miniQMT** | 股票/基金/指数/期权 | ✅ | ✅ | ✅ | ❌ | `xtquant>=250516.1.1` |
| **MyQuant** | 股票/基金 | ✅ | ✅ | ✅ | ❌ | `gm>=3.0.184` |
| **老虎证券** | 港股/美股/A股 | ✅ | ✅ | ✅ | ❌ | `tigeropen>=3.5.9` |
| **富途证券** | 港股/美股/A股/基金 | ✅ | ✅ | ✅ | ❌ | `futu-api>=10.7.6708` |
| **盈透证券** | 全球市场 | ✅ | ✅ | ✅ | ❌ | `ib_insync>=0.9.86` |
| **宽睿OES** | 国内股票 | ✅ | ✅ | ✅ | ❌ | 无（标准库） |

### 7.8 环境变量配置（.env）

```env
# ==================== 核心配置 ====================
AITRADING_MASTER_KEY=your_master_key_here
DATABASE_URL=sqlite:///data/trading.db
DATA_ROOT=data/

# ==================== TqSdk配置 ====================
TQ_USERNAME=your_tq_username
TQ_PASSWORD=your_tq_password
TQ_SIM_MODE=true

# ==================== miniQMT配置 ====================
XT_ACCOUNT_ID=your_xt_account_id
XT_PASSWORD=your_xt_password

# ==================== CTP配置 ====================
CTP_TD_ADDRESS=180.168.146.187:10100
CTP_MD_ADDRESS=180.168.146.187:10110
CTP_BROKER_ID=your_broker_id
CTP_USER_ID=your_user_id
CTP_PASSWORD=your_password
CTP_APP_ID=your_app_id
CTP_AUTH_CODE=your_auth_code

# ==================== Tushare配置 ====================
TUSHARE_TOKEN=your_tushare_token
```

### 7.9 依赖包安装

```bash
# 最小安装（仅内置数据源）
pip install fastapi uvicorn sqlalchemy pandas numpy loguru cryptography

# 完整安装
pip install -r requirements.txt

# 按需安装
pip install tqsdk>=3.7.1          # TqSdk
pip install xtquant>=250516.1.1   # miniQMT
pip install vnpy_ctp>=6.7.11      # CTP
pip install gm>=3.0.184           # 掘金量化
pip install tickflow>=0.1.0       # TickFlow
pip install akshare>=1.18.64      # AKShare
```

### 7.10 本地K线数据规范

#### 7.10.1 数据根目录

```
{DATA_ROOT} = data/（默认）
```

可通过 `.env` 文件中的 `DATA_ROOT` 配置自定义路径。

#### 7.10.2 数据存储结构

```
{DATA_ROOT}/
├── code/                          # K线数据根目录
│   └── d/                         # 日线数据
│       ├── {exchange}/            # 交易所目录
│       │   ├── {sub_dir}/         # 子目录
│       │   │   └── {symbol}_d.csv # K线数据文件
│       │   └── ...
│       └── ...
├── last/                          # 最后交易日数据
│   └── lk_{exchange}_d.csv        # 各交易所最后交易日数据
├── base/                          # 映射文件目录
│   ├── stock_codes.csv            # 股票映射
│   ├── fund_codes.csv             # 基金映射
│   ├── future_config.csv          # 期货品种配置
│   └── zscodes.csv                # 指数映射
├── equity/                        # 分红送股数据
│   ├── stock_equity_000.json
│   ├── stock_equity_600.json
│   └── ...
└── holidays.json                  # 节假日数据
```

#### 7.10.3 K线数据文件路径

**路径模板：**
```
{DATA_ROOT}/code/d/{exchange}/{sub_dir}/{symbol}_d.csv
```

**路径拼接规则：**

| 路径组成 | 来源 | 示例 |
|----------|------|------|
| `{DATA_ROOT}` | 系统配置 | `data/` |
| `code/d/` | 固定路径，表示日线K线数据 | `code/d/` |
| `{exchange}` | 交易所代码（小写） | `szse` |
| `{sub_dir}` | 根据品种类型从代码中截取 | `000` |
| `{symbol}` | 原代码或转换后的短代码 | `000001` |
| `_d.csv` | 固定后缀，`d` 表示日线周期 | `_d.csv` |

**sub_dir 截取规则：**

| 品种类型 | 规则 | 示例代码 | sub_dir |
|----------|------|----------|---------|
| 股票（A股） | 取代码前3位 | `000001` | `000` |
| 基金 | 取代码前3位 | `510050` | `510` |
| 期货 | 品种代码 | `rb2605` → `rb` | `rb` |
| 指数 | 取代码前4位（含前缀） | `zs_000001` | `zs_0` |

**完整示例：**

| 品种 | 代码 | 交易所 | 文件路径 |
|------|------|--------|----------|
| 股票(A股) | 000001 | szse | `/code/d/szse/000/000001_d.csv` |
| 股票(A股) | 600000 | sse | `/code/d/sse/600/600000_d.csv` |
| 基金 | 510050 | sse | `/code/d/sse/510/510050_d.csv` |
| 期货 | rb2605 | shfe | `/code/d/shfe/rb/rb05_d.csv` |
| 指数 | zs_000001 | idx | `/code/d/idx/zs_0/zs_000001_d.csv` |

#### 7.10.4 K线数据字段说明

| 列名 | 类型 | 说明 |
|------|------|------|
| 日期 | date | 交易日期 |
| 代码 | string | 证券代码 |
| 交易所 | string | 交易所代码 |
| 前收 | float | 前日收盘价 |
| 开盘 | float | 开盘价 |
| 最高 | float | 最高价 |
| 最低 | float | 最低价 |
| 收盘 | float | 收盘价 |
| 成交量 | int | 成交量（股/手） |
| 持仓量 | int | 期货：持仓量（手） |
| 成交金额 | float | 成交金额 |
| 涨跌幅度 | float | 涨跌幅（%） |

#### 7.10.5 证券类型枚举

| 枚举值 | 中文 | 英文 |
|--------|------|------|
| `s` | 股票 | stock |
| `d` | 基金 | fund |
| `f` | 期货 | future |
| `i` | 指数 | index |

#### 7.10.6 品种识别规则

| 代码特征 | 类型 | 交易所 | 说明 |
|----------|------|--------|------|
| `zs_` 开头 | 指数 | idx | 股票指数 |
| 6位数字，0/3/6/8/9开头 | 股票 | sse/szse/bse | A股 |
| 6位数字，1/5开头 | 基金 | sse/szse | 基金 |
| 字母+数字，非00结尾 | 期货 | 各期货交易所 | 期货合约 |

#### 7.10.7 交易所代码对照

| 市场 | 交易所代码 | K线数据路径 | 最后交易日文件名 |
|------|-----------|-------------|------------------|
| 上海证券交易所 | `sse` | `/code/d/sse/{sub_dir}/` | `lk_sse_d.csv` |
| 深圳证券交易所 | `szse` | `/code/d/szse/{sub_dir}/` | `lk_szse_d.csv` |
| 北京证券交易所 | `bse` | `/code/d/bse/{sub_dir}/` | `lk_bse_d.csv` |
| 上海期货交易所 | `shfe` | `/code/d/shfe/{sub_dir}/` | `lk_shfe_d.csv` |
| 大连商品交易所 | `dce` | `/code/d/dce/{sub_dir}/` | `lk_dce_d.csv` |
| 郑州商品交易所 | `czce` | `/code/d/czce/{sub_dir}/` | `lk_czce_d.csv` |
| 中国金融期货交易所 | `cffex` | `/code/d/cffex/{sub_dir}/` | `lk_cffex_d.csv` |
| 上海国际能源交易中心 | `ine` | `/code/d/ine/{sub_dir}/` | `lk_ine_d.csv` |
| 广州期货交易所 | `gfex` | `/code/d/gfex/{sub_dir}/` | `lk_gfex_d.csv` |

#### 7.10.8 配置路径汇总

| 配置项 | 路径 |
|--------|------|
| `DATA_ROOT` | `data/`（默认） |
| `KLINE_DATA_ROOT` | `{DATA_ROOT}/code/` |
| `LAST_DATA_ROOT` | `{DATA_ROOT}/last/` |
| `BASE_DATA_ROOT` | `{DATA_ROOT}/base/` |
| `STOCK_CODES_FILE` | `{DATA_ROOT}/base/stock_codes.csv` |
| `FUND_CODES_FILE` | `{DATA_ROOT}/base/fund_codes.csv` |
| `FUTURE_CONFIG_FILE` | `{DATA_ROOT}/base/future_config.csv` |
| `INDEX_CODES_FILE` | `{DATA_ROOT}/base/zscodes.csv` |
| `HOLIDAY_JSON_FILE` | `{DATA_ROOT}/holidays.json` |


## 第八章：回测引擎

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


## 第九章：策略引擎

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


## 第十章：交易执行层

### 9.1 模块总览（9个执行器）

| 执行器 | 适用市场 | 下单 | 撤单 | 持仓 | 资金 | 穿透式监管 | 依赖包 |
|--------|---------|:---:|:---:|:---:|:---:|:---------:|--------|
| TqSdk | 国内期货 | ✅ | ✅ | ✅ | ✅ | ❌ | `tqsdk>=3.7.1` |
| CTP | 国内期货 | ✅ | ✅ | ✅ | ✅ | ✅ | `vnpy_ctp>=6.7.11` |
| XTQuant | 国内股票 | ✅ | ✅ | ✅ | ✅ | ❌ | `xtquant>=250516.1.1` |
| MyQuant | 国内股票/期货 | ✅ | ✅ | ✅ | ✅ | ❌ | `gm>=3.0.184` |
| 老虎证券 | 港股/美股 | ✅ | ✅ | ✅ | ❌ | ❌ | `tigeropen>=3.5.9` |
| 富途证券 | 港股/美股 | ✅ | ✅ | ✅ | ❌ | ❌ | `futu-api>=10.7.6708` |
| 盈透证券 | 全球市场 | ✅ | ✅ | ✅ | ✅ | ❌ | `ib_insync>=0.9.86` |
| 宽睿OES | 国内股票 | ✅ | ✅ | ✅ | ❌ | ❌ | 无（标准库） |

### 9.2 执行器工厂（executor_factory.py）

与数据源工厂采用相同的懒加载机制，按品种自动路由到对应的交易接口。

### 9.3 交易接口详细说明

#### 9.3.1 CTP 交易执行器

**功能说明**：
- 完整实现穿透式监管（支持`app_id`和`auth_code`）
- 使用`vnpy_ctp.api`的`vnctptd`模块
- 支持`CThostFtdcTraderApi`全部核心接口

**支持操作**：
- 下单：`ReqOrderInsert`
- 撤单：`ReqOrderAction`
- 持仓查询：`ReqQryInvestorPosition`
- 资金查询：`ReqQryTradingAccount`

#### 9.3.2 TqSdk 交易执行器

**功能说明**：
- 支持模拟交易（TqSim）和实盘交易（TqAccount）
- 基于`insert_order`接口实现下单
- 自动连接天勤量化服务器

#### 9.3.3 miniQMT 交易执行器

**功能说明**：
- 通过`xt_trader`模块实现完整的股票交易功能
- 支持`order_stock`和`cancel_order`
- 需要QMT客户端运行

#### 9.3.4 MyQuant 交易执行器

**功能说明**：
- 掘金量化交易接口，使用Token认证
- 支持股票、期货交易
- 支持模拟和实盘

#### 9.3.5 宽睿OES 交易执行器

**功能说明**：
- 基于TCP Socket直连
- 适合极速交易场景
- 仅支持股票交易
- 下单和撤单通过JSON协议通信

**配置方式**（代码中配置）：
```python
executor = OESExecutor(
    host="127.0.0.1",
    port=9000,
    user_id="your_user_id",
    password="your_password",
    account_id="your_account_id"
)
```

### 9.4 订单监控器

**核心功能**：
1. 监控待成交订单（每5秒检查）
2. 超时自动撤单（默认30秒）
3. 自动重发（最多3次）


## 第十一章：风控管理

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


## 第十二章：AI模块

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


## 第十三章：因子层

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


## 第十四章：通知层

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

| 渠道 | 状态 | 说明 |
|------|:----:|------|
| 站内通知 | ✅ | 消息中心 |
| 企业微信 | ✅ | Webhook Markdown 消息 |
| 钉钉 | ✅ | Webhook + 签名支持 |
| 邮件 | ✅ | SMTP 异步发送 |
| 短信 | ✅ | 预留接口 |
| Webhook | ✅ | 自定义 Webhook |
| Telegram | ✅ | 预留接口 |


## 第十五章：存储层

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


## 第十六章：系统管理

### 15.1 概述

Django Admin 作为 AgiQuant 的内部管理后台，提供用户管理、角色管理和业务数据管理功能。

### 15.2 目录结构

```
src/admin/
├── __init__.py
├── manage.py                      # Django 管理工具
├── apps.py                        # Django 应用配置
├── admin.py                       # Admin 注册（12个模型）
├── models.py                      # Django ORM 模型（与 FastAPI 共用数据库）
├── views.py                       # 自定义视图（39个视图/API函数）
├── config/
│   ├── __init__.py
│   ├── settings.py                # Django 配置（含 SimpleUI 品牌/LOGO）
│   ├── urls.py                    # URL 路由（59条路由）
│   └── wsgi.py                    # WSGI 入口
├── templates/                     # HTML 模板（17个文件）
│   ├── base_site.html
│   ├── dashboard.html
│   └── ...（共17个模板文件）
└── static/                        # 静态文件
    ├── css/
    │   └── custom.css
    ├── js/
    │   ├── dashboard.js
    │   └── kline.js
    └── img/
        ├── logo.png
        └── login_logo.png
```

### 15.3 管理功能

| 模块 | 功能 | 访问路径 |
|------|------|----------|
| 用户管理 | CRUD、角色分配 | `/admin/auth/user/` |
| 策略实例 | 查看、搜索、筛选 | `/admin/agiquant/strategyinstance/` |
| 订单管理 | 查看、搜索、筛选 | `/admin/agiquant/order/` |
| 交易记录 | 查看交易明细 | `/admin/agiquant/trade/` |
| 每日权益 | 查看权益曲线 | `/admin/agiquant/dailyequity/` |
| 持仓快照 | 查看持仓历史 | `/admin/agiquant/position/` |
| 资金账户 | CRUD | `/admin/agiquant/fundingaccount/` |
| 回测任务 | 查看回测记录 | `/admin/agiquant/backtesttask/` |
| 风控规则 | CRUD | `/admin/agiquant/riskrule/` |
| 审计日志 | 查看（只读） | `/admin/agiquant/auditlog/` |

### 15.4 数据共享

Django ORM 与 FastAPI SQLAlchemy 共用同一数据库：
- 表结构由 SQLAlchemy 定义（`src/core/storage/orm/models.py`）
- Django 模型与之对应（`src/admin/models.py`）
- 两者共用 `data/trading.db`


## 第十七章：安全设计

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


## 第十八章：扩展机制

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


## 第十九章：性能优化

| 优化类型 | 实现方式 |
|----------|----------|
| 因子计算 | LRU Cache |
| 品种注册表 | 内存缓存 |
| 数据库查询 | SQLAlchemy 连接池 |
| 第三方适配器 | 懒加载 |
| 通知发送 | 异步并行 |


## 第二十章：核心业务流程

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


## 第二十一章：后端功能清单

### 20.1 总体完成度

| 模块类别 | 功能数量 | 状态 |
|---------|:--------:|:----:|
| 用户认证与权限 | 12项 | ✅ |
| 行情数据中心 | 15项 | ✅ |
| 策略管理体系 | 18项 | ✅ |
| 回测分析引擎 | 16项 | ✅ |
| 投资组合管理 | 10项 | ✅ |
| 交易执行系统 | 12项 | ✅ |
| 风险控制管理 | 14项 | ✅ |
| 账户管理系统 | 10项 | ✅ |
| 配置管理中心 | 12项 | ✅ |
| 报告中心 | 10项 | ✅ |
| 归因分析 | 8项 | ✅ |
| 系统监控运维 | 10项 | ✅ |
| 数据管理 | 8项 | ✅ |
| 消息通知 | 9项 | ✅ |
| 因子与指标库 | 12项 | ✅ |
| AI大模型集成 | 6项 | ✅ |
| 策略导出与互操作 | 8项 | ✅ |
| **总计** | **180项** | **✅ 100%** |

### 20.2 技术规格

#### 支持的K线周期（17种）

| 分类 | 周期 |
|------|------|
| 分笔 | tick |
| 分钟 | 1m, 3m, 5m, 15m, 30m, 45m |
| 小时 | 1h, 2h, 4h, 6h, 12h |
| 日线 | 1d |
| 周线 | 1w |
| 月线 | 1M |
| 季线 | 3M |
| 年线 | 1Y |

#### 订单状态

| 状态 | 说明 |
|------|------|
| 待成交 | 等待成交 |
| 部分成交 | 部分成交 |
| 已成交 | 全部成交 |
| 已撤销 | 用户撤销 |
| 已拒绝 | 风控拒绝 |


## 第二十二章：总结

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
| **接口层** | 28个API模块 + WebSocket实时行情 |

### 功能统计

| 类别 | 功能数 | 状态 |
|------|:------:|:----:|
| 后端 API | 80+ | ✅ |
| 管理页面 | 17 | ✅ |
| 策略实现 | 20 | ✅ |
| 数据源适配器 | 16 | ✅ |
| 交易执行器 | 9 | ✅ |
| 通知渠道 | 7 | ✅ |
| K线周期 | 17 | ✅ |
| 技术因子 | 17 | ✅ |
| 基本面因子 | 16 | ✅ |
| 风控规则 | 6 | ✅ |
| 熔断级别 | 4 | ✅ |
| 数据库表 | 16 | ✅ |


**文档结束**
